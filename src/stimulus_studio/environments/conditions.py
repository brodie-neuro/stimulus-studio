# Copyright 2026 Stimulus Studio contributors.
# Licensed under the Apache License, Version 2.0.
"""Reproducible experimental environment condition resolver and variable-isolation auditor.

Supports changing individual environmental variables (environment identity, prop identity,
prop colour/location/orientation/visibility/count, lighting intensity/temperature/time-of-day,
material overrides, background clutter, door position, camera preset/distance/focal/resolution,
and frame rate) while preserving unrelated parameters and explicitly recording all departures
from requested settings.
"""
from __future__ import annotations

import copy
import hashlib
import json
import math
import random
from pathlib import Path
from typing import Any

from .cameras import (
    CLOSE_DETAIL_DISTANCE_M,
    PRODUCTION_RESOLUTION,
    solve_research_camera,
)
from .lighting import resolve_lighting_condition
from .placement import ENVIRONMENT_STAGING_SPECS, get_proxy_spec, get_staging_spec
from .props import (
    compute_constraint_offset,
    get_common_prop,
    get_environment_props,
    validate_rgb_color,
)
from .registry import CANONICAL_ENV_ID_MAP, SUITE_TO_CANONICAL_ID_MAP, default_registry, resolve_env_alias, validate_env_id
from .validation import check_fps_consistency

CONDITION_SCHEMA_VERSION = 1

CAMERA_PRESETS: dict[str, dict[str, Any]] = {
    'standard_full_body': {
        'camera_id': 'CAMERA_STANDARD',
        'framing_mode': 'full_body',
        'distance_m': 3.5,
        'target_projected_height_fraction': 0.62,
    },
    'wide_context': {
        'camera_id': 'CAMERA_WIDE',
        'framing_mode': 'wide_context',
        'distance_m': 4.6,
        'target_projected_height_fraction': 0.45,
    },
    'upper_body': {
        'camera_id': 'CAMERA_MEDIUM',
        'framing_mode': 'upper_body',
        'distance_m': 2.6,
        'target_projected_height_fraction': 0.72,
    },
    'close_detail': {
        'camera_id': 'CAMERA_CLOSE',
        'framing_mode': 'close_detail',
        'distance_m': CLOSE_DETAIL_DISTANCE_M,
        'target_projected_height_fraction': 0.72,
    },
}

VALID_CLUTTER_LEVELS = frozenset({'minimal', 'standard', 'full'})


def _canonical_sha256(payload: Any) -> str:
    encoded = json.dumps(payload, sort_keys=True, separators=(',', ':'), allow_nan=False).encode('utf-8')
    return hashlib.sha256(encoded).hexdigest()


def _resolve_anchor_xyz(env_id: str, anchor: str | None, location_m: Any) -> tuple[list[float], str]:
    key = resolve_env_alias(env_id)
    if location_m is not None:
        if not isinstance(location_m, (list, tuple)) or len(location_m) != 3:
            raise ValueError(f'Prop location_m must be a 3-element coordinate list: {location_m!r}')
        coords = []
        for v in location_m:
            if not isinstance(v, (int, float)) or isinstance(v, bool) or not math.isfinite(float(v)):
                raise ValueError(f'Invalid coordinate value in location_m: {v!r}')
            coords.append(round(float(v), 4))
        return coords, anchor or 'CUSTOM_COORDINATE'

    anchor_name = anchor or 'PROP_ANCHOR_01'
    if key in ENVIRONMENT_STAGING_SPECS and anchor_name in ENVIRONMENT_STAGING_SPECS[key]:
        val = ENVIRONMENT_STAGING_SPECS[key][anchor_name]
        if isinstance(val, list) and len(val) == 3:
            return [round(float(v), 4) for v in val], anchor_name
    if anchor_name == 'PROP_ANCHOR_01':
        return [0.0, 0.5, 0.0], anchor_name
    raise ValueError(f'Unknown anchor {anchor_name!r} for environment {env_id!r}')


def resolve_condition(
    config: dict[str, Any],
    *,
    strict_fps: bool = False,
    strict_camera_conflicts: bool = True,
) -> dict[str, Any]:
    """Validate and resolve a declarative experimental condition JSON into an explicit execution spec.

    Records EVERY departure from requested settings in ``departures`` (e.g., FPS mismatch
    against environment native FPS, clamped door position, or non-strict camera conflicts).
    """
    if not isinstance(config, dict):
        raise ValueError('Condition configuration must be a JSON object')

    env_id = validate_env_id(config.get('environment'))
    reg = default_registry()
    env_entry = reg.get(env_id) if reg.has(env_id) else {'env_id': env_id, 'native_fps': 24, 'title': env_id}
    native_fps = int(env_entry.get('native_fps', 24))

    seed = config.get('seed', 42)
    if not isinstance(seed, int) or isinstance(seed, bool):
        raise ValueError(f'seed must be an integer: {seed!r}')
    rng = random.Random(seed)

    departures: list[dict[str, Any]] = []

    # 1. Explicit FPS validation (never silently changes timing)
    requested_fps = config.get('fps', native_fps)
    if not isinstance(requested_fps, int) or isinstance(requested_fps, bool) or not (1 <= requested_fps <= 240):
        raise ValueError(f'Invalid fps: {requested_fps!r}')
    fps_policy = 'strict' if strict_fps else 'explicit_override'
    fps_check = check_fps_consistency(native_fps, requested_fps, policy=fps_policy)
    if not fps_check['ok']:
        raise ValueError(fps_check['message'])
    if fps_check['departure_recorded']:
        departures.append(
            {
                'parameter': 'fps',
                'requested': requested_fps,
                'environment_native': native_fps,
                'reason': fps_check['message'],
            }
        )

    # 2. Lighting resolution
    lighting = resolve_lighting_condition(config.get('lighting'))

    # 3. Camera resolution
    cam_in = dict(config.get('camera') or {})
    preset_key = str(cam_in.get('preset', 'standard_full_body'))
    if preset_key not in CAMERA_PRESETS:
        known = ', '.join(sorted(CAMERA_PRESETS))
        raise ValueError(f'Unknown camera preset {preset_key!r}. Available: {known}')
    cam_base = dict(CAMERA_PRESETS[preset_key])

    staging = get_staging_spec(env_id) if resolve_env_alias(env_id) in ENVIRONMENT_STAGING_SPECS else {
        'proxy': 'adult',
        'ACTOR_SPAWN_01': [0.0, 0.0, 0.0],
        'camera_azimuth_deg': 0.0,
    }
    proxy = get_proxy_spec(staging.get('proxy', 'adult'))
    raw_res = cam_in.get('resolution', list(PRODUCTION_RESOLUTION))
    if not isinstance(raw_res, (list, tuple)) or len(raw_res) != 2:
        raise ValueError(f'camera.resolution must be [width, height]: {raw_res!r}')
    res_tuple = (int(raw_res[0]), int(raw_res[1]))

    dist_req = cam_in.get('distance_m', cam_base['distance_m'])
    focal_req = cam_in.get('focal_length_mm', None)
    proj_req = cam_in.get(
        'target_projected_height_fraction',
        None if (focal_req is not None and 'target_projected_height_fraction' not in cam_in) else cam_base['target_projected_height_fraction'],
    )
    azimuth_deg = float(cam_in.get('azimuth_deg', staging.get('camera_azimuth_deg', 0.0)))
    elevation_deg = float(cam_in.get('elevation_deg', 0.0))

    camera = solve_research_camera(
        camera_id=str(cam_in.get('id', cam_base['camera_id'])),
        actor_spawn_m=staging['ACTOR_SPAWN_01'],
        actor_height_m=float(cam_in.get('actor_height_m', proxy['height_m'])),
        framing_mode=str(cam_in.get('framing_mode', cam_base['framing_mode'])),
        distance_m=float(dist_req) if dist_req is not None else None,
        focal_length_mm=float(focal_req) if focal_req is not None else None,
        target_projected_height_fraction=float(proj_req) if proj_req is not None else None,
        azimuth_deg=azimuth_deg,
        elevation_deg=elevation_deg,
        eye_level_m=float(cam_in['eye_level_m']) if cam_in.get('eye_level_m') is not None else None,
        resolution=res_tuple,
        exposure_ev=lighting['exposure_ev'],
        strict_conflicts=strict_camera_conflicts,
    )
    if camera.get('conflict_report'):
        departures.append(
            {
                'parameter': 'camera',
                'requested': cam_in,
                'reason': camera['conflict_report']['message'],
            }
        )

    # 4. Props resolution (with unique semantic ID checks and repeatable seeded jitter if requested)
    raw_props = config.get('props', [])
    if not isinstance(raw_props, list):
        raise ValueError('props must be a list of prop specifications')
    seen_prop_ids: set[str] = set()
    resolved_props: list[dict[str, Any]] = []

    for idx, p_in in enumerate(raw_props):
        if not isinstance(p_in, dict):
            raise ValueError(f'props[{idx}] must be an object')
        pid = str(p_in.get('id') or '').strip()
        if not pid:
            raise ValueError(f'props[{idx}] missing non-empty "id"')
        if pid in seen_prop_ids:
            raise ValueError(f'Duplicate prop id in condition: {pid!r}')
        seen_prop_ids.add(pid)

        asset_name = str(p_in.get('asset') or '').strip()
        prop_def = get_common_prop(asset_name)
        loc_m, anchor_used = _resolve_anchor_xyz(env_id, p_in.get('anchor'), p_in.get('location_m'))

        jitter_m = float(p_in.get('random_xy_jitter_m', 0.0))
        if jitter_m < 0.0 or not math.isfinite(jitter_m):
            raise ValueError(f'Invalid random_xy_jitter_m on prop {pid!r}: {jitter_m!r}')
        if jitter_m > 0.0:
            loc_m = [
                round(loc_m[0] + rng.uniform(-jitter_m, jitter_m), 4),
                round(loc_m[1] + rng.uniform(-jitter_m, jitter_m), 4),
                loc_m[2],
            ]

        rot_in = p_in.get('rotation_deg', [0.0, 0.0, 0.0])
        if not isinstance(rot_in, (list, tuple)) or len(rot_in) != 3:
            raise ValueError(f'rotation_deg on prop {pid!r} must be [rx, ry, rz]')
        rot_deg = [round(float(a), 3) for a in rot_in]
        if p_in.get('random_yaw', False):
            rot_deg[2] = round(rng.uniform(0.0, 360.0), 3)

        color_rgb = validate_rgb_color(p_in['color_rgb']) if 'color_rgb' in p_in and p_in['color_rgb'] is not None else prop_def['default_color_rgb']
        visible = bool(p_in.get('visible', True))
        count = int(p_in.get('count', 1))
        if isinstance(p_in.get('count', 1), bool) or not (1 <= count <= 25):
            raise ValueError(f'Prop count on {pid!r} must be integer in [1, 25]')

        resolved_props.append(
            {
                'id': pid,
                'semantic_id': f'COND_PROP_{pid.upper()}',
                'asset': prop_def['asset'],
                'license': prop_def['license'],
                'anchor': anchor_used,
                'location_m': loc_m,
                'rotation_deg': rot_deg,
                'color_rgb': color_rgb,
                'visible': visible,
                'count': count,
                'dimensions_m': prop_def['dimensions_m'],
                'pivot': prop_def['pivot'],
                'collision_shape': prop_def['collision_shape'],
            }
        )

    # 5. Door position & environment-native interactive elements
    door_pos = config.get('door_position', 0.0)
    env_doors = [p for p in get_environment_props(env_id) if 'door' in p.get('category', '')]
    door_controls: list[dict[str, Any]] = []
    for dspec in env_doors:
        ctrl = compute_constraint_offset(dspec['interaction'], float(door_pos))
        if ctrl['clamped']:
            departures.append(
                {
                    'parameter': f'door_position:{dspec["semantic_id"]}',
                    'requested': door_pos,
                    'resolved': ctrl['normalized_value'],
                    'reason': 'Requested door_position was outside [0.0, 1.0] and was clamped explicitly.',
                }
            )
        door_controls.append(
            {
                'semantic_id': dspec['semantic_id'],
                'mesh_pattern': dspec['mesh_pattern'],
                **ctrl,
            }
        )

    # 6. Background clutter & material overrides
    clutter = str(config.get('background_clutter', 'standard'))
    if clutter not in VALID_CLUTTER_LEVELS:
        raise ValueError(f'Invalid background_clutter {clutter!r}; expected one of {sorted(VALID_CLUTTER_LEVELS)}')

    raw_mats = config.get('material_overrides', {})
    if not isinstance(raw_mats, dict):
        raise ValueError('material_overrides must be a mapping of material_name -> override dict')
    material_overrides: dict[str, dict[str, Any]] = {}
    for mname, mov in sorted(raw_mats.items()):
        if not isinstance(mov, dict):
            raise ValueError(f'material_overrides[{mname!r}] must be an object')
        clean_ov: dict[str, Any] = {}
        if 'base_color_rgb' in mov:
            clean_ov['base_color_rgb'] = validate_rgb_color(mov['base_color_rgb'])
        if 'roughness' in mov:
            r_val = float(mov['roughness'])
            if not math.isfinite(r_val) or not (0.0 <= r_val <= 1.0):
                raise ValueError(f'Material roughness out of [0, 1]: {r_val!r}')
            clean_ov['roughness'] = round(r_val, 4)
        if 'metallic' in mov:
            met_val = float(mov['metallic'])
            if not math.isfinite(met_val) or not (0.0 <= met_val <= 1.0):
                raise ValueError(f'Material metallic out of [0, 1]: {met_val!r}')
            clean_ov['metallic'] = round(met_val, 4)
        material_overrides[str(mname)] = clean_ov

    resolved_core = {
        'schema_version': CONDITION_SCHEMA_VERSION,
        'environment': env_id,
        'environment_native_fps': native_fps,
        'fps': requested_fps,
        'seed': seed,
        'camera': camera,
        'lighting': lighting,
        'props': resolved_props,
        'door_position': round(max(0.0, min(1.0, float(door_pos))), 4),
        'door_controls': door_controls,
        'background_clutter': clutter,
        'material_overrides': material_overrides,
    }
    return {
        **resolved_core,
        'requested': copy.deepcopy(config),
        'departures': departures,
        'condition_sha256': _canonical_sha256(resolved_core),
    }


def load_and_resolve_condition(
    path: str | Path,
    *,
    strict_fps: bool = False,
    strict_camera_conflicts: bool = True,
) -> dict[str, Any]:
    raw = json.loads(Path(path).read_text(encoding='utf-8'))
    return resolve_condition(raw, strict_fps=strict_fps, strict_camera_conflicts=strict_camera_conflicts)


def audit_variable_isolation(
    resolved_a: dict[str, Any],
    resolved_b: dict[str, Any],
    *,
    expected_changed: set[str] | frozenset[str] | tuple[str, ...],
) -> dict[str, Any]:
    """Prove that changing only ``expected_changed`` top-level variables leaves all others identical."""
    tracked_keys = (
        'environment',
        'fps',
        'seed',
        'camera',
        'lighting',
        'props',
        'door_position',
        'door_controls',
        'background_clutter',
        'material_overrides',
    )
    changed = [k for k in tracked_keys if resolved_a.get(k) != resolved_b.get(k)]
    expected_set = set(expected_changed)
    unexpected = sorted(set(changed) - expected_set)
    missing_expected = sorted(expected_set - set(changed))
    return {
        'ok': (len(unexpected) == 0 and len(missing_expected) == 0),
        'changed_keys': sorted(changed),
        'expected_changed': sorted(expected_set),
        'unexpected_changes': unexpected,
        'unchanged_expected': missing_expected,
    }
