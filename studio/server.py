# Copyright 2026 Stimulus Studio contributors.
# Licensed under the Apache License, Version 2.0.
"""Portable, pure-Python localhost research Studio web server for Stimulus Studio.

Zero machine-specific paths, zero external runtime dependencies, and zero automatic
desktop executable launches. Exposes read-only catalog inspection, condition resolution,
and non-visual factorial dry-run endpoints bound strictly to 127.0.0.1.
"""
from __future__ import annotations

import json
import re
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, unquote, urlparse

from stimulus_studio import __version__, characters, environments, experiment

STATIC_DIR = Path(__file__).resolve().parent / 'static'
_LOOPBACK_HOST_RE = re.compile(r'^(?:127\.0\.0\.1|localhost)(?::\d+)?$')


class PortableStudioHandler(BaseHTTPRequestHandler):
    """Localhost-only JSON and static UI handler for the portable Stimulus Studio web interface."""

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return

    def _send_json(self, payload: dict[str, Any], status: int = 200) -> None:
        raw = json.dumps(payload, indent=2, allow_nan=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(raw)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(raw)

    def _send_static(self, rel_name: str) -> None:
        target = (STATIC_DIR / rel_name).resolve()
        if not target.is_file() or STATIC_DIR.resolve() not in target.parents:
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        ctype = 'text/html; charset=utf-8' if target.suffix == '.html' else (
            'application/javascript; charset=utf-8' if target.suffix == '.js' else 'text/plain; charset=utf-8'
        )
        data = target.read_bytes()
        self.send_response(200)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _require_loopback_json(self) -> bool:
        host = self.headers.get('Host', '')
        origin = self.headers.get('Origin')
        ctype = self.headers.get_content_type()
        if not _LOOPBACK_HOST_RE.fullmatch(host):
            self._send_json({'error': 'Loopback Host header required.'}, 403)
            return False
        if origin is not None and origin != f'http://{host}':
            self._send_json({'error': 'Cross-origin POST requests are blocked.'}, 403)
            return False
        if ctype != 'application/json':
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
            return self._send_json({'ok': True, 'software': 'stimulus-studio', 'version': __version__})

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
                res = experiment.run_dry_run(spec, asset_root=None)
                return self._send_json({'ok': True, **res})

            self._send_json({'error': f'Unknown endpoint: {path}'}, 404)
        except Exception as exc:
            self._send_json({'error': str(exc)}, 400)


def create_studio_server(host: str = '127.0.0.1', port: int = 8765) -> ThreadingHTTPServer:
    """Create a loopback-bound ThreadingHTTPServer for the portable Studio UI."""
    if host not in ('127.0.0.1', 'localhost'):
        raise ValueError('Portable Studio server must bind to loopback (127.0.0.1 or localhost) only')
    return ThreadingHTTPServer((host, int(port)), PortableStudioHandler)


def run_studio_server(host: str = '127.0.0.1', port: int = 8765) -> int:
    httpd = create_studio_server(host=host, port=port)
    bound = httpd.server_address[1]
    print(f'Stimulus Studio portable UI listening on http://{host}:{bound} (Ctrl+C to stop)', flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
    return 0
