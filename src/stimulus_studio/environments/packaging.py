# Copyright 2026 Stimulus Studio contributors.
# Licensed under the Apache License, Version 2.0.
"""Portable environment package builder and clean-machine installer.

Supports two distribution modes:
1. ``standalone``: Every required external texture, model, and HDRI is bundled inside
   ``<env_id>/assets/`` so the environment opens on a clean machine with zero external setup.
2. ``shared_library``: References a shared CC0 asset root (``--shared-assets``) to avoid
   duplicating textures/HDRIs/models across laboratories installing multiple environments.
"""
from __future__ import annotations

import json
import os
import shutil
import uuid
import zipfile
from pathlib import Path
from typing import Any

from .loader import normalize_rel_posix, safe_resolve_under
from .manifest import (
    ENV_METADATA_SCHEMA_VERSION,
    compute_directory_checksums,
    format_checksums_text,
    sha256_file,
)
from .registry import COORDINATE_CONVENTION, default_registry, validate_env_id
from .validation import validate_environment_package

APACHE_2_SUMMARY = (
    'Apache License, Version 2.0\n'
    'Original Stimulus Studio Python software, scene-construction code, metadata schemas,\n'
    'and procedural graphics are licensed under the Apache License, Version 2.0:\n'
    'https://www.apache.org/licenses/LICENSE-2.0\n'
)

CC0_1_SUMMARY = (
    'Creative Commons Zero v1.0 Universal (CC0 1.0 Public Domain Dedication)\n'
    'Third-party PBR texture sets, HDRIs, and photogrammetry models sourced from Poly Haven\n'
    'are dedicated to the Public Domain under CC0 1.0 Universal:\n'
    'https://creativecommons.org/publicdomain/zero/1.0/\n'
    'Third-party assets retain their original CC0 1.0 status and are NOT relicensed under Apache-2.0.\n'
)


def _atomic_write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f'.{path.name}.{uuid.uuid4().hex[:8]}.tmp')
    try:
        tmp.write_text(text, encoding='utf-8', newline='\n')
        tmp.replace(path)
    finally:
        if tmp.exists():
            try:
                tmp.unlink()
            except OSError:
                pass


def _copy_if_needed(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists() and dst.stat().st_size == src.stat().st_size:
        if sha256_file(dst) == sha256_file(src):
            return
    shutil.copy2(src, dst)


def _render_package_readme(meta: dict[str, Any]) -> str:
    env_id = meta['env_id']
    title = meta.get('title', env_id)
    mode = meta.get('package_mode', 'standalone')
    fps = meta.get('native_fps', 24)
    dep_n = len(meta.get('dependencies', []))
    lines = [
        f'# {env_id} — {title}',
        '',
        meta.get('description', 'Standalone editable Blender environment package for Stimulus Studio.'),
        '',
        '## Package Summary',
        '',
        f'- **Environment ID:** `{env_id}`',
        f'- **Package Mode:** `{mode}`',
        f'- **Native Frame Rate:** `{fps} FPS` (configure your experimental recipe explicitly to match or record an override)',
        f'- **External Dependencies:** `{dep_n}` verified relative files',
        f'- **Contains Characters / Armatures:** `No` (`armature_count = {meta.get("armature_count", 0)}`)',
        '- **Coordinates:** Right-handed metres (`+Z` up, `+Y` forward, structural floor `Z = 0.000 m`)',
        '',
        '## Opening in Blender',
        '',
        '1. Open `environment.blend` in Blender 4.5 LTS or newer (no workspace paths or private repositories required).',
        '2. Verify checksums and dependencies from the command line:',
        '',
        '```bash',
        f'stimulus-studio environments validate ./{env_id}',
        '```',
        '',
        '## Licensing',
        '',
        '- Original scene assembly code, metadata, and procedural graphics: **Apache-2.0** (`LICENSES/LICENSE-APACHE-2.0.txt`).',
        '- Third-party PBR textures, HDRIs, and photogrammetry models: **CC0 1.0 Universal** (`LICENSES/LICENSE-CC0-1.0.txt`, `LICENSES/THIRD_PARTY_NOTICES.md`).',
        '',
    ]
    return '\n'.join(lines)


def package_environment(
    env_id: str,
    *,
    source_blend: str | Path,
    output_dir: str | Path,
    asset_root: str | Path | None = None,
    dependencies: list[str] | tuple[str, ...] = (),
    previews: dict[str, str | Path] | None = None,
    metadata_extra: dict[str, Any] | None = None,
    third_party_notices_text: str | None = None,
    apache_license_path: str | Path | None = None,
    shared_library_mode: bool = False,
    create_zip: bool = False,
    overwrite: bool = False,
) -> dict[str, Any]:
    """Assemble a verified portable environment package directory (and optional ZIP archive)."""
    eid = validate_env_id(env_id)
    blend_src = Path(source_blend).expanduser().resolve()
    if not blend_src.is_file():
        raise FileNotFoundError(f'Source Blender file not found: {blend_src}')

    out_root = Path(output_dir).expanduser().resolve()
    pkg_dir = out_root / eid
    if pkg_dir.exists():
        if not overwrite:
            raise FileExistsError(f'Target package directory already exists: {pkg_dir}')
        shutil.rmtree(pkg_dir)

    pkg_dir.mkdir(parents=True, exist_ok=True)
    lic_dir = pkg_dir / 'LICENSES'
    assets_dir = pkg_dir / 'assets'
    previews_dir = pkg_dir / 'previews'
    for d in (lic_dir, assets_dir, previews_dir):
        d.mkdir(parents=True, exist_ok=True)

    # Copy Blender scene
    blend_dst = pkg_dir / 'environment.blend'
    shutil.copy2(blend_src, blend_dst)

    # Copy/record external dependencies
    dep_records: list[dict[str, Any]] = []
    if dependencies:
        if asset_root is None:
            raise FileNotFoundError(
                f'Environment {eid} declares {len(dependencies)} dependencies, but no --asset-root was provided.'
            )
        src_asset_root = Path(asset_root).expanduser().resolve()
        for raw_dep in sorted(set(dependencies)):
            clean_rel = normalize_rel_posix(raw_dep)
            rel_under_assets = clean_rel[len('assets/'):] if clean_rel.startswith('assets/') else clean_rel
            src_file = safe_resolve_under(src_asset_root, rel_under_assets)
            if not src_file.is_file():
                raise FileNotFoundError(f'Dependency file missing from asset_root ({src_asset_root}): {rel_under_assets}')
            if not shared_library_mode:
                dst_file = safe_resolve_under(assets_dir, rel_under_assets)
                _copy_if_needed(src_file, dst_file)
            dep_records.append(
                {
                    'relative_path': f'assets/{rel_under_assets}',
                    'size_bytes': src_file.stat().st_size,
                    'sha256': sha256_file(src_file),
                }
            )

    # Copy preview images
    preview_rels: list[str] = []
    for target_name, raw_preview in sorted((previews or {}).items()):
        p_src = Path(raw_preview).expanduser().resolve()
        if not p_src.is_file():
            raise FileNotFoundError(f'Preview image not found: {p_src}')
        safe_name = Path(target_name).name
        p_dst = safe_resolve_under(previews_dir, safe_name)
        shutil.copy2(p_src, p_dst)
        preview_rels.append(f'previews/{safe_name}')

    # Write LICENSES/
    if apache_license_path is not None and Path(apache_license_path).is_file():
        shutil.copy2(Path(apache_license_path), lic_dir / 'LICENSE-APACHE-2.0.txt')
    else:
        _atomic_write_text(lic_dir / 'LICENSE-APACHE-2.0.txt', APACHE_2_SUMMARY)
    _atomic_write_text(lic_dir / 'LICENSE-CC0-1.0.txt', CC0_1_SUMMARY)
    notices = third_party_notices_text or (
        '# Third-Party Asset Notices\n\n'
        'External PBR textures, HDRIs, and photogrammetry models referenced by this environment\n'
        'are sourced from Poly Haven under CC0 1.0 Universal (Public Domain).\n'
    )
    _atomic_write_text(lic_dir / 'THIRD_PARTY_NOTICES.md', notices)

    # Merge built-in registry defaults if known
    reg = default_registry()
    reg_defaults = reg.get(eid) if reg.has(eid) else {}
    extra = dict(metadata_extra or {})

    meta: dict[str, Any] = {
        'schema_version': ENV_METADATA_SCHEMA_VERSION,
        'env_id': eid,
        'slug': extra.get('slug') or reg_defaults.get('slug', eid),
        'title': extra.get('title') or reg_defaults.get('title', eid),
        'suite': extra.get('suite') or reg_defaults.get('suite', 'custom'),
        'category': extra.get('category') or reg_defaults.get('category', 'custom'),
        'description': extra.get('description') or reg_defaults.get('description', ''),
        'package_mode': 'shared_library' if shared_library_mode else 'standalone',
        'blend_file': 'environment.blend',
        'software_license': 'Apache-2.0',
        'third_party_asset_license': 'CC0-1.0',
        'native_fps': int(extra.get('native_fps', reg_defaults.get('native_fps', 24))),
        'coordinate_convention': extra.get('coordinate_convention', COORDINATE_CONVENTION),
        'armature_count': int(extra.get('armature_count', 0)),
        'contains_characters': bool(extra.get('contains_characters', False)),
        'dependencies': dep_records,
        'previews': preview_rels,
        'markers': extra.get('markers', []),
        'cameras': extra.get('cameras', []),
        'props': extra.get('props', []),
        'benchmarks': extra.get('benchmarks', {}),
    }
    for key, val in extra.items():
        if key not in meta:
            meta[key] = val

    _atomic_write_text(pkg_dir / 'environment.json', json.dumps(meta, indent=2, allow_nan=False) + '\n')
    _atomic_write_text(pkg_dir / 'README.md', _render_package_readme(meta))

    # Write deterministic SHA-256 checksums across all files in package
    checksums = compute_directory_checksums(pkg_dir)
    _atomic_write_text(pkg_dir / 'checksums.sha256', format_checksums_text(checksums))

    # Self-validate immediately
    val = validate_environment_package(
        pkg_dir,
        shared_assets_root=asset_root if shared_library_mode else None,
        verify_hashes=True,
    )
    if not val['ok']:
        raise RuntimeError(f'Packaged environment {eid} failed self-validation: {val["errors"]}')

    zip_path: Path | None = None
    zip_sha: str | None = None
    if create_zip:
        zip_path = out_root / f'{eid}.zip'
        if zip_path.exists() and not overwrite:
            raise FileExistsError(f'Archive already exists: {zip_path}')
        tmp_zip = out_root / f'.{eid}.{uuid.uuid4().hex[:8]}.zip.tmp'
        try:
            with zipfile.ZipFile(tmp_zip, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
                for p in sorted(pkg_dir.rglob('*')):
                    if p.is_file():
                        arcname = f'{eid}/{p.relative_to(pkg_dir).as_posix()}'
                        zf.write(p, arcname)
            tmp_zip.replace(zip_path)
        finally:
            if tmp_zip.exists():
                try:
                    tmp_zip.unlink()
                except OSError:
                    pass
        zip_sha = sha256_file(zip_path)
        _atomic_write_text(out_root / f'{eid}.zip.sha256', f'{zip_sha}  {zip_path.name}\n')

    total_bytes = sum(p.stat().st_size for p in pkg_dir.rglob('*') if p.is_file())
    return {
        'ok': True,
        'env_id': eid,
        'package_dir': str(pkg_dir),
        'package_mode': meta['package_mode'],
        'file_count': len(checksums) + 1,
        'package_bytes': total_bytes,
        'dependency_count': len(dep_records),
        'zip_path': str(zip_path) if zip_path else None,
        'zip_sha256': zip_sha,
        'zip_bytes': zip_path.stat().st_size if zip_path else None,
        'validation': val,
    }


def _safe_extract_zip(archive_path: Path, dest_dir: Path) -> Path:
    """Safely extract an environment package ZIP (blocks zip-slip traversal) and return package dir."""
    dest_root = dest_dir.expanduser().resolve()
    dest_root.mkdir(parents=True, exist_ok=True)
    extracted_roots: set[str] = set()

    with zipfile.ZipFile(archive_path, 'r') as zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            rel = normalize_rel_posix(info.filename)
            extracted_roots.add(rel.split('/')[0])
            target = safe_resolve_under(dest_root, rel)
            target.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(info, 'r') as src, target.open('wb') as dst:
                shutil.copyfileobj(src, dst)

    if (dest_root / 'environment.json').is_file():
        return dest_root
    if len(extracted_roots) == 1:
        cand = dest_root / next(iter(extracted_roots))
        if (cand / 'environment.json').is_file():
            return cand
    raise ValueError(f'Archive {archive_path} does not contain a valid environment.json package root')


def install_environment(
    source: str | Path,
    dest_root: str | Path,
    *,
    shared_assets_root: str | Path | None = None,
    verify: bool = True,
    overwrite: bool = False,
) -> dict[str, Any]:
    """Install a packaged environment from a directory or ZIP archive into ``dest_root``.

    If ``shared_assets_root`` is supplied, bundled files under ``assets/`` are copied into
    ``shared_assets_root`` (deduplicated by SHA-256) and the installed package can resolve
    shared assets without duplication.
    """
    src = Path(source).expanduser().resolve()
    dst_root = Path(dest_root).expanduser().resolve()
    dst_root.mkdir(parents=True, exist_ok=True)

    staging_parent = dst_root / f'.install_stage_{uuid.uuid4().hex[:8]}'
    try:
        if src.is_file() and src.suffix.lower() == '.zip':
            staged_pkg = _safe_extract_zip(src, staging_parent)
        elif src.is_dir() and (src / 'environment.json').is_file():
            staged_pkg = staging_parent / src.name
            shutil.copytree(src, staged_pkg)
        else:
            raise FileNotFoundError(
                f'Install source must be an environment package directory or .zip archive: {src}'
            )

        meta = json.loads((staged_pkg / 'environment.json').read_text(encoding='utf-8'))
        eid = validate_env_id(meta.get('env_id'))

        # Verify integrity before moving into final destination
        if verify:
            pre_val = validate_environment_package(
                staged_pkg,
                shared_assets_root=shared_assets_root,
                verify_hashes=True,
            )
            if not pre_val['ok']:
                raise ValueError(f'Package {eid} failed pre-install verification: {pre_val["errors"]}')

        final_dir = safe_resolve_under(dst_root, eid)
        if final_dir.exists():
            if not overwrite:
                raise FileExistsError(f'Environment {eid} is already installed at {final_dir} (pass overwrite=True to replace)')
            shutil.rmtree(final_dir)

        shutil.move(str(staged_pkg), str(final_dir))

        shared_synced = 0
        if shared_assets_root is not None:
            shared_root = Path(shared_assets_root).expanduser().resolve()
            shared_root.mkdir(parents=True, exist_ok=True)
            pkg_assets = final_dir / 'assets'
            if pkg_assets.is_dir():
                for asset_file in sorted(pkg_assets.rglob('*')):
                    if asset_file.is_file():
                        rel = asset_file.relative_to(pkg_assets).as_posix()
                        dst_shared = safe_resolve_under(shared_root, rel)
                        _copy_if_needed(asset_file, dst_shared)
                        shared_synced += 1

        validation = validate_environment_package(
            final_dir,
            shared_assets_root=shared_assets_root,
            verify_hashes=verify,
        )
        if verify and not validation['ok']:
            raise ValueError(f'Installed environment {eid} failed verification: {validation["errors"]}')

        return {
            'ok': True,
            'env_id': eid,
            'installed_dir': str(final_dir),
            'shared_assets_synced': shared_synced,
            'validation': validation,
        }
    finally:
        if staging_parent.exists():
            shutil.rmtree(staging_parent, ignore_errors=True)
