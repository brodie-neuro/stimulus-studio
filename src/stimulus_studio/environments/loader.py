# Copyright 2026 Stimulus Studio contributors.
# Licensed under the Apache License, Version 2.0.
"""Cross-platform path resolution, configuration loading, and Blender detection.

Zero machine-specific paths, drive letters, or OS-locked assumptions. Supports paths
containing spaces, offline operation once assets are installed, and explicit missing-dependency
diagnostics.
"""
from __future__ import annotations

import json
import os
import platform
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

_DRIVE_RE = re.compile(r'^[A-Za-z]:[/\\]')
_PERSONAL_PATH_PATTERNS = (
    re.compile(r'(?i)(?:^|[/\\])users[/\\][^/\\]+[/\\]'),
    re.compile(r'(?i)appdata[/\\]local[/\\]temp'),
    re.compile(r'(?i)^/home/[^/]+/'),
)


def load_environment_config(config_path: str | Path | None = None) -> dict[str, Any]:
    """Load an optional JSON configuration file for asset/environment/output roots."""
    raw_path = config_path or os.environ.get('STIMULUS_STUDIO_CONFIG')
    if not raw_path:
        return {}
    path = Path(raw_path).expanduser().resolve()
    if not path.is_file():
        raise FileNotFoundError(f'Environment configuration file not found: {path}')
    data = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(data, dict):
        raise ValueError(f'Environment configuration must be a JSON object: {path}')
    return data


def normalize_rel_posix(raw_path: str | Path) -> str:
    """Normalize a portable relative dependency path to clean POSIX form, rejecting unsafe paths."""
    text = str(raw_path).strip()
    if not text:
        raise ValueError('Dependency path must be a non-empty relative path')
    if text.startswith('//'):
        text = text[2:]
    if _DRIVE_RE.match(text) or text.startswith('/') or text.startswith('\\'):
        raise ValueError(f'Dependency path must be relative (found absolute/drive path): {raw_path!r}')
    if any(pat.search(text) for pat in _PERSONAL_PATH_PATTERNS):
        raise ValueError(f'Dependency path contains machine-specific or temporary directory segments: {raw_path!r}')

    parts = [p for p in text.replace('\\', '/').split('/') if p and p != '.']
    if not parts:
        raise ValueError(f'Invalid empty relative path: {raw_path!r}')
    if any(p == '..' for p in parts):
        raise ValueError(f'Relative dependency path must not traverse upward with "..": {raw_path!r}')
    return '/'.join(parts)


def safe_resolve_under(root: str | Path, rel_path: str | Path) -> Path:
    """Resolve a clean relative path strictly beneath ``root`` (supports spaces cleanly)."""
    rel = normalize_rel_posix(rel_path)
    root_resolved = Path(root).expanduser().resolve()
    candidate = (root_resolved / Path(*rel.split('/'))).resolve()
    if candidate != root_resolved and root_resolved not in candidate.parents:
        raise ValueError(f'Path {rel_path!r} escapes root directory {root_resolved}')
    return candidate


def resolve_asset_root(
    asset_root: str | Path | None = None,
    *,
    config: dict[str, Any] | None = None,
    must_exist: bool = False,
) -> Path | None:
    """Resolve the configurable shared CC0 asset library root across CLI, config, and env vars."""
    cfg = config or {}
    raw = asset_root or cfg.get('asset_root') or os.environ.get('STIMULUS_STUDIO_ASSETS')
    if not raw:
        if must_exist:
            raise FileNotFoundError(
                'No asset library root configured. Pass --asset-root <path> or set STIMULUS_STUDIO_ASSETS.'
            )
        return None
    resolved = Path(raw).expanduser().resolve()
    if must_exist and not resolved.is_dir():
        raise FileNotFoundError(
            f'Configured asset library root does not exist: {resolved}\n'
            'Install a standalone environment package or point --asset-root / STIMULUS_STUDIO_ASSETS to your CC0 library.'
        )
    return resolved


def resolve_environment_root(
    env_root: str | Path | None = None,
    *,
    config: dict[str, Any] | None = None,
) -> Path | None:
    """Resolve the configurable installed environments directory."""
    cfg = config or {}
    raw = env_root or cfg.get('environments_root') or os.environ.get('STIMULUS_STUDIO_ENVIRONMENTS')
    if not raw:
        return None
    return Path(raw).expanduser().resolve()


def resolve_environment_package_dir(
    target: str | Path,
    *,
    env_root: str | Path | None = None,
    config: dict[str, Any] | None = None,
) -> Path:
    """Locate an installed environment package directory by direct path or ID under ``env_root``."""
    direct = Path(target).expanduser()
    if direct.is_dir() and (direct / 'environment.json').is_file():
        return direct.resolve()

    root = resolve_environment_root(env_root, config=config)
    if root is not None:
        rel = normalize_rel_posix(str(target))
        cand = safe_resolve_under(root, rel)
        if cand.is_dir() and (cand / 'environment.json').is_file():
            return cand
        raise FileNotFoundError(
            f'Environment package {str(target)!r} was not found under {root} '
            f'(expected {cand / "environment.json"}).'
        )

    raise FileNotFoundError(
        f'Environment package not found at {direct}. Supply a package directory path or set --env-root / STIMULUS_STUDIO_ENVIRONMENTS.'
    )


def resolve_dependency_file(
    env_dir: str | Path,
    rel_asset_path: str,
    *,
    shared_assets_root: str | Path | None = None,
) -> tuple[Path, str]:
    """Resolve an environment dependency against standalone ``env_dir/assets`` or a shared asset library.

    Returns ``(resolved_path, resolution_source)`` where ``resolution_source`` is
    ``'package'`` or ``'shared_assets'``. Raises ``FileNotFoundError`` with an explicit
    diagnostic if not found in either location.
    """
    clean_rel = normalize_rel_posix(rel_asset_path)
    pkg_root = Path(env_dir).expanduser().resolve()

    # Standalone package stores files under `env_dir/assets/<rel>` (or `env_dir/<rel>` if already prefixed with `assets/`).
    rel_under_assets = clean_rel[len('assets/'):] if clean_rel.startswith('assets/') else clean_rel
    pkg_candidate = safe_resolve_under(pkg_root / 'assets', rel_under_assets)
    if pkg_candidate.is_file():
        return pkg_candidate, 'package'

    if shared_assets_root is not None:
        shared_root = Path(shared_assets_root).expanduser().resolve()
        shared_candidate = safe_resolve_under(shared_root, rel_under_assets)
        if shared_candidate.is_file():
            return shared_candidate, 'shared_assets'

    searched = [str(pkg_candidate)]
    if shared_assets_root is not None:
        searched.append(str(Path(shared_assets_root).expanduser().resolve() / Path(*rel_under_assets.split('/'))))
    raise FileNotFoundError(
        f'Missing environment dependency {clean_rel!r}. Searched: {", ".join(searched)}. '
        'Install the standalone package or provide --shared-assets pointing to the shared CC0 asset library.'
    )


def detect_blender(
    *,
    explicit_path: str | Path | None = None,
    search_roots: list[Path] | tuple[Path, ...] = (),
) -> dict[str, Any]:
    """Cross-platform Blender executable & version auto-detection."""
    candidates: list[Path] = []
    for raw in (explicit_path, os.environ.get('STIMULUS_STUDIO_BLENDER'), os.environ.get('BLENDER_BIN')):
        if raw:
            candidates.append(Path(raw).expanduser())

    which_bin = shutil.which('blender')
    if which_bin:
        candidates.append(Path(which_bin))

    for root in search_roots:
        r = Path(root).expanduser()
        if r.is_dir():
            for pat in ('blender*/blender.exe', 'blender*/blender', 'blender*/Blender.app/Contents/MacOS/Blender'):
                candidates.extend(sorted(r.glob(pat), reverse=True))

    system = platform.system().lower()
    if system == 'darwin':
        candidates.append(Path('/Applications/Blender.app/Contents/MacOS/Blender'))
    elif system == 'windows':
        pf = Path(os.environ.get('ProgramFiles', r'C:\Program Files')) / 'Blender Foundation'
        if pf.is_dir():
            candidates.extend(sorted(pf.glob('Blender */blender.exe'), reverse=True))

    seen: set[str] = set()
    for cand in candidates:
        key = str(cand)
        if key in seen or not cand.is_file():
            continue
        seen.add(key)
        try:
            proc = subprocess.run([str(cand), '--version'], capture_output=True, text=True, timeout=10, check=False)
            first_line = (proc.stdout or '').splitlines()[0].strip() if proc.stdout else ''
            m = re.search(r'(\d+\.\d+(?:\.\d+)?)', first_line)
            version_str = m.group(1) if m else None
            version_tuple = tuple(int(p) for p in version_str.split('.')) if version_str else None
            return {
                'found': True,
                'executable': str(cand.resolve()),
                'version_banner': first_line or None,
                'version': version_str,
                'version_tuple': list(version_tuple) if version_tuple else None,
            }
        except OSError:
            continue

    return {
        'found': False,
        'executable': None,
        'version_banner': None,
        'version': None,
        'version_tuple': None,
    }
