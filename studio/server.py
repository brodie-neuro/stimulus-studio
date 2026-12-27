# Copyright 2026 Stimulus Studio contributors.
# Licensed under the Apache License, Version 2.0.
"""Portable, pure-Python localhost research Studio web server for Stimulus Studio.

Zero machine-specific paths, zero external runtime dependencies, zero local Blender
rendering, and zero automatic desktop executable launches. Exposes loopback-only
(127.0.0.1) catalog inspection, installed-asset & preview serving, condition resolution,
side-by-side variable-isolation diffing, factorial dry-run planning, and remote GPU
batch script generation.
"""
from __future__ import annotations

import json
import os
import re
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, unquote, urlparse

from stimulus_studio import __version__, batch, characters, environments, experiment, fetch

STATIC_DIR = Path(__file__).resolve().parent / 'static'
_LOOPBACK_HOST_RE = re.compile(r'^(?:127\.0\.0\.1|localhost)(?::\d+)?$')
_SAFE_PREVIEW_NAME_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9_.-]{0,127}\.png$', re.IGNORECASE)


class PortableStudioHandler(BaseHTTPRequestHandler):
    """Localhost-only JSON, PNG preview, and static UI handler for the portable Studio interface."""

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return

    def _assets_root(self) -> Path | None:
        raw = getattr(self.server, 'assets_root', None)
        return Path(raw).resolve() if raw is not None else None

    def _send_json(self, payload: dict[str, Any], status: int = 200) -> None:
        raw = json.dumps(payload, indent=2, allow_nan=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(raw)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(raw)

    def _send_bytes(self, data: bytes, content_type: str) -> None:
        self.send_response(200)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(data)

    def _send_static(self, rel_name: str) -> None:
        target = (STATIC_DIR / rel_name).resolve()
        if not target.is_file() or STATIC_DIR.resolve() not in target.parents:
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        ctype = 'text/html; charset=utf-8' if target.suffix == '.html' else (
            'application/javascript; charset=utf-8' if target.suffix == '.js' else 'text/plain; charset=utf-8'
        )
        self._send_bytes(target.read_bytes(), ctype)

    def _send_preview(self, env_id: str, filename: str) -> None:
        if not _SAFE_PREVIEW_NAME_RE.fullmatch(filename):
            return self._send_json({'error': 'Invalid preview filename (.png required).'}, 403)
        assets_root = self._assets_root()
        if assets_root is None:
            return self._send_json({'error': 'No local --assets-root configured.'}, 404)
        try:
            suite_id = environments.resolve_env_alias(env_id)
        except ValueError as exc:
            return self._send_json({'error': str(exc)}, 400)

        for base in (assets_root / 'environments', assets_root):
            for cand_name in (suite_id, env_id):
                prev_dir = base / cand_name / 'previews'
                if not prev_dir.is_dir():
                    continue
                try:
                    target = environments.safe_resolve_under(prev_dir, filename)
                except ValueError:
                    return self._send_json({'error': 'Blocked path traversal attempt.'}, 403)
                if target.is_file():
                    return self._send_bytes(target.read_bytes(), 'image/png')
        self._send_json({'error': f'Preview {filename!r} not found for installed environment {env_id!r}.'}, 404)

    def _drain_request_body(self) -> None:
        try:
            length = int(self.headers.get('Content-Length', '0'))
            if 0 < length <= 1_048_576:
                self.rfile.read(length)
        except Exception:
            pass

    def _require_loopback_json(self) -> bool:
        host = self.headers.get('Host', '')
        origin = self.headers.get('Origin')
        ctype = self.headers.get_content_type()
        if not _LOOPBACK_HOST_RE.fullmatch(host):
            self._drain_request_body()
            self._send_json({'error': 'Loopback Host header required.'}, 403)
            return False
        if origin is not None and origin != f'http://{host}':
            self._drain_request_body()
            self._send_json({'error': 'Cross-origin POST requests are blocked.'}, 403)
            return False
        if ctype != 'application/json':
            self._drain_request_body()
            self._send_json({'error': 'Content-Type: application/json required.'}, 403)
            return False
        return True

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = unquote(parsed.path)
        qs = parse_qs(parsed.query)

        if path in ('/', '/index.html'):
            return self._send_static('index.html')
        if path == '/static/app.js':
            return self._send_static('app.js')

        if path == '/api/health':
            return self._send_json({
                'ok': True,
                'software': 'stimulus-studio',
                'version': __version__,
                'assets_root': str(self._assets_root()) if self._assets_root() is not None else None,
                'local_render_enabled': False,
            })

        if path == '/api/assets/status':
            status = fetch.inspect_installed_assets(self._assets_root())
            for env in status['environments']:
                env['preview_urls'] = [f"/api/previews/{env['canonical_id']}/{p}" for p in env['previews']]
            return self._send_json({'ok': True, **status})

        if path.startswith('/api/previews/'):
            parts = [p for p in path[len('/api/previews/'):].split('/') if p]
            if len(parts) != 2:
                return self._send_json({'error': 'Expected /api/previews/<env_id>/<filename.png>'}, 400)
            return self._send_preview(parts[0], parts[1])

        if path == '/api/environments':
            reg = environments.default_registry()
            suite = qs.get('suite', [None])[0]
            category = qs.get('category', [None])[0]
            return self._send_json({
                'ok': True,
                'environments': reg.list_environments(suite=suite, category=category),
                'common_props': environments.list_common_props(),
            })

        if path == '/api/characters':
            pub_only = qs.get('public_only', ['false'])[0].lower() == 'true'
            return self._send_json({
                'ok': True,
                'characters': characters.list_characters(public_only=pub_only),
                'clip_inventory': characters.clip_inventory(),
            })

        self._send_json({'error': f'Not found: {path}'}, 404)

    def do_POST(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = unquote(parsed.path)
        if not self._require_loopback_json():
            return
        try:
            length = int(self.headers.get('Content-Length', '0'))
            body = json.loads(self.rfile.read(length).decode('utf-8')) if length > 0 else {}
            if not isinstance(body, dict):
                raise ValueError('JSON body must be an object')
        except Exception as exc:
            return self._send_json({'error': f'Invalid JSON body: {exc}'}, 400)

        try:
            if path == '/api/environments/resolve-condition':
                resolved = environments.resolve_condition(
                    body,
                    strict_fps=bool(body.get('strict_fps', False)),
                )
                return self._send_json({'ok': True, 'resolved': resolved})

            if path == '/api/environments/diff-conditions':
                cond_a_raw = body.get('condition_a')
                cond_b_raw = body.get('condition_b')
                if not isinstance(cond_a_raw, dict) or not isinstance(cond_b_raw, dict):
                    raise ValueError('Provide JSON objects "condition_a" and "condition_b"')
                strict_fps = bool(body.get('strict_fps', False))
                resolved_a = environments.resolve_condition(cond_a_raw, strict_fps=strict_fps)
                resolved_b = environments.resolve_condition(cond_b_raw, strict_fps=strict_fps)
                exp_changed = body.get('expected_changed')
                exp_set = set(exp_changed) if isinstance(exp_changed, list) else set()
                isolation = environments.audit_variable_isolation(
                    resolved_a,
                    resolved_b,
                    expected_changed=exp_set,
                )
                tracked = (
                    'environment', 'fps', 'seed', 'camera', 'lighting',
                    'props', 'door_position', 'door_controls',
                    'background_clutter', 'material_overrides',
                )
                isolation['unchanged_keys'] = [k for k in tracked if k not in set(isolation['changed_keys'])]
                return self._send_json({
                    'ok': True,
                    'condition_a': resolved_a,
                    'condition_b': resolved_b,
                    'isolation': isolation,
                })

            if path == '/api/experiment/dry-run':
                spec = experiment.default_recipe_spec(
                    actors=body.get('actors', experiment.DEFAULT_ACTORS),
                    environments=body.get('environments', experiment.DEFAULT_ENVIRONMENTS),
                    props=body.get('props', experiment.DEFAULT_PROPS),
                    seed=int(body.get('seed', experiment.DEFAULT_SEED)),
                    repeats=int(body.get('repeats', 1)),
                    duration_s=float(body.get('duration_s', experiment.DEFAULT_DURATION_S)),
                    fps=int(body.get('fps', experiment.DEFAULT_FPS)),
                    fps_policy=str(body.get('fps_policy', 'strict')),
                )
                res = experiment.run_dry_run(spec, asset_root=self._assets_root())
                return self._send_json({'ok': True, **res})

            if path == '/api/batch/plan':
                spec = experiment.default_recipe_spec(
                    actors=body.get('actors', ('C1', 'ML1')),
                    environments=body.get('environments', ('E01', 'E04')),
                    props=body.get('props', ('apple', 'orange')),
                    seed=int(body.get('seed', experiment.DEFAULT_SEED)),
                    repeats=int(body.get('repeats', 1)),
                    duration_s=float(body.get('duration_s', experiment.DEFAULT_DURATION_S)),
                    fps=int(body.get('fps', 24)),
                    fps_policy=str(body.get('fps_policy', 'strict')),
                )
                planned = batch.plan_batch(
                    spec,
                    output_dir=None,
                    assets_root=self._assets_root(),
                    profile=str(body.get('profile', 'production')),
                    engine=str(body.get('engine', 'CYCLES')),
                    camera_preset=str(body.get('camera_preset', 'standard_full_body')),
                    lighting_preset=str(body.get('lighting_preset', 'standard')),
                    strict_fps=bool(body.get('strict_fps', False)),
                )
                return self._send_json(planned)

            self._send_json({'error': f'Unknown endpoint: {path}'}, 404)
        except Exception as exc:
            self._send_json({'error': str(exc)}, 400)


def create_studio_server(
    host: str = '127.0.0.1',
    port: int = 8765,
    *,
    assets_root: str | Path | None = None,
) -> ThreadingHTTPServer:
    """Create a loopback-bound ThreadingHTTPServer for the portable Studio UI."""
    if host not in ('127.0.0.1', 'localhost'):
        raise ValueError('Portable Studio server must bind to loopback (127.0.0.1 or localhost) only')
    httpd = ThreadingHTTPServer((host, int(port)), PortableStudioHandler)
    env_assets = os.environ.get('STIMULUS_STUDIO_ASSETS')
    resolved_root = Path(assets_root).resolve() if assets_root is not None else (
        Path(env_assets).resolve() if env_assets else None
    )
    httpd.assets_root = resolved_root  # type: ignore[attr-defined]
    return httpd


def run_studio_server(
    host: str = '127.0.0.1',
    port: int = 8765,
    *,
    assets_root: str | Path | None = None,
) -> int:
    httpd = create_studio_server(host=host, port=port, assets_root=assets_root)
    bound = httpd.server_address[1]
    print(f'Stimulus Studio portable UI listening on http://{host}:{bound} (Ctrl+C to stop)', flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
    return 0
