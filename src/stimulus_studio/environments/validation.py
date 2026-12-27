# Copyright 2026 Stimulus Studio contributors.
# Licensed under the Apache License, Version 2.0.
"""Automated validation engine for portable environment packages and frame-rate consistency.

All validation summaries are computed strictly from actual inspection results and never
hard-coded as passing.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .loader import normalize_rel_posix, resolve_dependency_file, safe_resolve_under
from .manifest import ENV_METADATA_SCHEMA_VERSION, verify_checksums
from .registry import validate_env_id

VALID_FPS_POLICIES = frozenset({'strict', 'explicit_override'})


def check_fps_consistency(
    environment_fps: int,
    recipe_fps: int,
    *,
    policy: str = 'strict',
) -> dict[str, Any]:
    """Validate environment FPS against experimental recipe FPS without silent timing changes."""
    if policy not in VALID_FPS_POLICIES:
        raise ValueError(f'Invalid fps_policy {policy!r}; expected one of {sorted(VALID_FPS_POLICIES)}')
    if not isinstance(environment_fps, int) or isinstance(environment_fps, bool) or not (1 <= environment_fps <= 240):
        raise ValueError(f'Invalid environment_fps: {environment_fps!r}')
    if not isinstance(recipe_fps, int) or isinstance(recipe_fps, bool) or not (1 <= recipe_fps <= 240):
        raise ValueError(f'Invalid recipe_fps: {recipe_fps!r}')

    matches = (environment_fps == recipe_fps)
    if matches:
        return {
            'ok': True,
            'consistent': True,
            'environment_fps': environment_fps,
            'recipe_fps': recipe_fps,
            'policy': policy,
            'departure_recorded': False,
            'message': f'Environment FPS ({environment_fps}) matches recipe FPS ({recipe_fps}).',
        }

    if policy == 'strict':
        return {
            'ok': False,
            'consistent': False,
            'environment_fps': environment_fps,
            'recipe_fps': recipe_fps,
            'policy': policy,
            'departure_recorded': False,
            'message': (
                f'Frame-rate mismatch: environment uses {environment_fps} FPS while recipe requests {recipe_fps} FPS. '
                'Pass matching --fps or explicit override policy so timing is never altered silently.'
            ),
        }

    return {
        'ok': True,
        'consistent': False,
        'environment_fps': environment_fps,
        'recipe_fps': recipe_fps,
        'policy': policy,
        'departure_recorded': True,
        'message': (
            f'Explicit FPS override recorded: environment native {environment_fps} FPS overridden to recipe {recipe_fps} FPS; '
            'planned frame indices must be verified at the target frame rate.'
        ),
    }


def _collect_semantic_ids(meta: dict[str, Any]) -> tuple[list[str], list[str]]:
    """Collect semantic IDs from markers, cameras, and props and detect duplicates."""
    seen: set[str] = set()
    all_ids: list[str] = []
    dups: list[str] = []

    def _add(raw_id: Any, source_label: str) -> None:
        if not isinstance(raw_id, str) or not raw_id.strip():
            dups.append(f'INVALID_EMPTY_ID:{source_label}')
            return
        all_ids.append(raw_id)
        if raw_id in seen:
            dups.append(raw_id)
        seen.add(raw_id)

    for marker in meta.get('markers', []):
        if isinstance(marker, dict):
            _add(marker.get('id'), 'marker')
    for cam in meta.get('cameras', []):
        if isinstance(cam, dict):
            _add(cam.get('id') or cam.get('name'), 'camera')
    for prop in meta.get('props', []):
        if isinstance(prop, dict):
            _add(prop.get('semantic_id') or prop.get('id'), 'prop')

    return all_ids, dups


def validate_environment_package(
    env_dir: str | Path,
    *,
    shared_assets_root: str | Path | None = None,
    recipe_fps: int | None = None,
    fps_policy: str = 'strict',
    verify_hashes: bool = True,
) -> dict[str, Any]:
    """Validate an installed or packaged environment directory and return a structured report."""
    root = Path(env_dir).expanduser().resolve()
    errors: list[str] = []
    warnings: list[str] = []
    checks: dict[str, bool] = {}

    if not root.is_dir():
        return {
            'ok': False,
            'env_dir': str(root),
            'env_id': None,
            'errors': [f'Environment package directory does not exist: {root}'],
            'warnings': [],
            'checks': {'directory_exists': False},
        }
    checks['directory_exists'] = True

    meta_path = root / 'environment.json'
    if not meta_path.is_file():
        errors.append('Missing environment.json metadata file')
        checks['metadata_present'] = False
        return {
            'ok': False,
            'env_dir': str(root),
            'env_id': None,
            'errors': errors,
            'warnings': warnings,
            'checks': checks,
        }
    checks['metadata_present'] = True

    try:
        meta = json.loads(meta_path.read_text(encoding='utf-8'))
    except (OSError, json.JSONDecodeError) as exc:
        errors.append(f'Malformed environment.json: {exc}')
        checks['metadata_valid_json'] = False
        return {
            'ok': False,
            'env_dir': str(root),
            'env_id': None,
            'errors': errors,
            'warnings': warnings,
            'checks': checks,
        }
    checks['metadata_valid_json'] = isinstance(meta, dict)
    if not isinstance(meta, dict):
        errors.append('environment.json root must be a JSON object')
        return {'ok': False, 'env_dir': str(root), 'env_id': None, 'errors': errors, 'warnings': warnings, 'checks': checks}

    env_id: str | None = None
    try:
        env_id = validate_env_id(meta.get('env_id'))
        checks['valid_env_id'] = True
    except ValueError as exc:
        checks['valid_env_id'] = False
        errors.append(str(exc))

    schema_v = meta.get('schema_version')
    checks['schema_version'] = (schema_v == ENV_METADATA_SCHEMA_VERSION)
    if not checks['schema_version']:
        errors.append(f'Unsupported environment.json schema_version: {schema_v!r}')

    # Blend file check
    blend_rel = meta.get('blend_file', 'environment.blend')
    try:
        blend_path = safe_resolve_under(root, blend_rel)
        blend_exists = blend_path.is_file() and blend_path.stat().st_size > 0
        checks['blend_present'] = blend_exists
        if not blend_exists:
            errors.append(f'Missing or empty Blender file: {blend_rel}')
    except ValueError as exc:
        checks['blend_present'] = False
        errors.append(f'Invalid blend_file path: {exc}')

    # Character-free isolation check
    arm_count = meta.get('armature_count', 0)
    has_chars = bool(meta.get('contains_characters', False))
    checks['character_free'] = (arm_count == 0 and not has_chars)
    if not checks['character_free']:
        errors.append(
            f'Environment package must contain zero character assets (armature_count={arm_count}, contains_characters={has_chars})'
        )

    # License directory & third-party license separation check
    lic_dir = root / 'LICENSES'
    checks['licenses_present'] = lic_dir.is_dir() and any(lic_dir.iterdir())
    if not checks['licenses_present']:
        errors.append('Missing LICENSES/ directory with software and third-party license notices')

    third_party_lic = meta.get('third_party_asset_license')
    if third_party_lic == 'Apache-2.0':
        checks['license_separation'] = False
        errors.append('Third-party assets must not be relicensed as Apache-2.0')
    else:
        checks['license_separation'] = True

    # Semantic object identifier uniqueness check
    semantic_ids, dup_ids = _collect_semantic_ids(meta)
    checks['unique_semantic_ids'] = (len(dup_ids) == 0)
    if dup_ids:
        errors.append(f'Duplicate or invalid semantic object identifiers: {sorted(set(dup_ids))}')

    # Dependency resolution & portable relative path checks
    deps = meta.get('dependencies', [])
    if not isinstance(deps, list):
        errors.append('environment.json "dependencies" must be a list')
        checks['dependencies_resolved'] = False
        missing_deps: list[str] = ['INVALID_DEPENDENCIES_FIELD']
        resolved_sources: dict[str, int] = {}
    else:
        missing_deps = []
        resolved_sources = {'package': 0, 'shared_assets': 0}
        invalid_paths: list[str] = []
        for dep in deps:
            dep_rel = dep.get('relative_path') if isinstance(dep, dict) else dep
            if not isinstance(dep_rel, str):
                invalid_paths.append(repr(dep))
                continue
            try:
                clean = normalize_rel_posix(dep_rel)
            except ValueError as exc:
                invalid_paths.append(f'{dep_rel!r}: {exc}')
                continue
            try:
                _, src_kind = resolve_dependency_file(root, clean, shared_assets_root=shared_assets_root)
                resolved_sources[src_kind] = resolved_sources.get(src_kind, 0) + 1
            except FileNotFoundError:
                missing_deps.append(clean)
        if invalid_paths:
            errors.append(f'Non-portable dependency paths found: {invalid_paths[:5]}')
        if missing_deps:
            errors.append(f'Missing {len(missing_deps)} external dependencies: {missing_deps[:5]}')
        checks['portable_relative_paths'] = (len(invalid_paths) == 0)
        checks['dependencies_resolved'] = (len(missing_deps) == 0 and len(invalid_paths) == 0)

    # Checksum verification
    checksum_report: dict[str, Any] | None = None
    if verify_hashes:
        checksum_report = verify_checksums(root)
        checks['checksums_verified'] = bool(checksum_report['ok'])
        if not checksum_report['ok']:
            errors.append(
                f"Checksum verification failed (missing={len(checksum_report['missing'])}, mismatched={len(checksum_report['mismatched'])})"
            )

    # Frame-rate consistency check
    env_fps = meta.get('native_fps', 24)
    fps_report: dict[str, Any] | None = None
    if recipe_fps is not None:
        try:
            fps_report = check_fps_consistency(env_fps, recipe_fps, policy=fps_policy)
            checks['fps_consistent'] = bool(fps_report['ok'])
            if not fps_report['ok']:
                errors.append(fps_report['message'])
            elif fps_report['departure_recorded']:
                warnings.append(fps_report['message'])
        except ValueError as exc:
            checks['fps_consistent'] = False
            errors.append(str(exc))

    # Optional preview presence warning
    previews = meta.get('previews', [])
    if isinstance(previews, list):
        for prev in previews:
            try:
                p_file = safe_resolve_under(root, prev)
                if not p_file.is_file():
                    warnings.append(f'Declared preview image not found: {prev}')
            except ValueError as exc:
                errors.append(f'Invalid preview path: {exc}')

    return {
        'ok': len(errors) == 0,
        'env_dir': str(root),
        'env_id': env_id,
        'package_mode': meta.get('package_mode', 'standalone'),
        'native_fps': env_fps,
        'semantic_id_count': len(semantic_ids),
        'dependency_count': len(deps) if isinstance(deps, list) else 0,
        'dependency_sources': resolved_sources,
        'missing_dependency_count': len(missing_deps),
        'missing_dependencies': missing_deps,
        'armature_count': arm_count,
        'checksum_report': checksum_report,
        'fps_report': fps_report,
        'checks': checks,
        'warnings': warnings,
        'errors': errors,
    }


def validate_all_packages(
    env_root: str | Path,
    *,
    shared_assets_root: str | Path | None = None,
    recipe_fps: int | None = None,
    fps_policy: str = 'strict',
    verify_hashes: bool = True,
) -> dict[str, Any]:
    """Validate every packaged environment beneath ``env_root`` and reject duplicate env IDs."""
    root = Path(env_root).expanduser().resolve()
    if not root.is_dir():
        raise FileNotFoundError(f'Environments directory not found: {root}')

    pkg_dirs = sorted(p.parent for p in root.glob('*/environment.json'))
    results: list[dict[str, Any]] = []
    seen_ids: dict[str, str] = {}
    duplicate_ids: list[str] = []

    for pkg_dir in pkg_dirs:
        rep = validate_environment_package(
            pkg_dir,
            shared_assets_root=shared_assets_root,
            recipe_fps=recipe_fps,
            fps_policy=fps_policy,
            verify_hashes=verify_hashes,
        )
        eid = rep.get('env_id')
        if eid:
            if eid in seen_ids:
                duplicate_ids.append(eid)
                rep['ok'] = False
                rep['errors'].append(f'Duplicate environment identifier {eid!r} also found in {seen_ids[eid]}')
            else:
                seen_ids[eid] = str(pkg_dir)
        results.append(rep)

    passed = sum(1 for r in results if r['ok'])
    total_missing = sum(int(r.get('missing_dependency_count', 0)) for r in results)
    total_arms = sum(int(r.get('armature_count', 0)) for r in results)

    return {
        'ok': (len(results) > 0 and passed == len(results) and len(duplicate_ids) == 0),
        'env_root': str(root),
        'total': len(results),
        'passed': passed,
        'failed': len(results) - passed,
        'duplicate_env_ids': sorted(set(duplicate_ids)),
        'missing_dependencies': total_missing,
        'armatures_found': total_arms,
        'results': results,
    }
