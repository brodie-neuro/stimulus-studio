"""Non-visual factorial experiment recipe builder and dry-run validator.

Python 3.11+ standard library only. Never renders, never invokes Blender, and never
invokes a motion engine. All event timings generated here are explicitly labelled as
``planned`` (zero-based frames and seconds) and are never called ``measured``.
"""
from __future__ import annotations

import argparse
import copy
import csv
import hashlib
import io
import itertools
import json
import math
import os
from pathlib import Path
import random
import re
import sys
from typing import Any
import uuid

SCHEMA_VERSION = 1
TIMING_BASIS = 'planned'

DEFAULT_ACTORS = ('C1', 'C2')
DEFAULT_ENVIRONMENTS = ('E1', 'E2')
DEFAULT_PROPS = ('apple', 'orange')

DEFAULT_CAMERA = {
    'id': 'matched_front',
    'lens_mm': 35.0,
    'location_m': [0.0, -3.2, 1.55],
    'target_m': [0.0, 0.4, 1.15],
}

DEFAULT_LIGHTING = {
    'id': 'soft_window',
    'key_kelvin': 5500,
    'exposure': 0.0,
}

DEFAULT_MOTION = {
    'clip': 'pick_and_replace',
    'source_id': 'canonical_pick_and_replace_v1',
}

DEFAULT_PLANNED_EVENTS = (
    {'event_type': 'onset', 'planned_frame_zero_based': 0},
    {'event_type': 'reach_start', 'planned_frame_zero_based': 30},
    {'event_type': 'first_contact', 'planned_frame_zero_based': 60},
    {'event_type': 'lift', 'planned_frame_zero_based': 72},
    {'event_type': 'release', 'planned_frame_zero_based': 96},
    {'event_type': 'end', 'planned_frame_zero_based': 119},
)

DEFAULT_DURATION_S = 4.0
DEFAULT_FPS = 30
DEFAULT_SEED = 42

_ID_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$')

_FACTOR_CONFOUND_NOTES = {
    'actor': 'Switching actors may require trajectory verification if body proportions or limb lengths differ.',
    'environment': 'Switching environments alters background geometry and indirect bounce even under matched lighting settings.',
    'prop': 'Changing prop (for example apple versus orange) also varies visual colour and shape.',
}

_REQUIRED_EVENT_TYPES = ('onset', 'first_contact', 'end')


def _is_finite_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(float(value))


def _is_strict_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _validate_id_list(values: Any, label: str) -> list[str]:
    if not isinstance(values, (list, tuple)) or not values:
        raise ValueError(f'{label} must be a non-empty list of identifiers')
    out: list[str] = []
    seen: set[str] = set()
    for raw in values:
        if not isinstance(raw, str) or not _ID_RE.fullmatch(raw) or '..' in raw:
            raise ValueError(f'Invalid {label} identifier: {raw!r}')
        if raw in seen:
            raise ValueError(f'Duplicate {label} identifier: {raw!r}')
        seen.add(raw)
        out.append(raw)
    return out


def _canonical_hash(payload: Any) -> str:
    encoded = json.dumps(payload, sort_keys=True, separators=(',', ':'), allow_nan=False).encode('utf-8')
    return hashlib.sha256(encoded).hexdigest()


def _validate_planned_events(events: Any, fps: int, total_frames: int) -> list[dict[str, Any]]:
    if not isinstance(events, (list, tuple)) or not events:
        raise ValueError('planned_events must be a non-empty list')
    normalized: list[dict[str, Any]] = []
    seen_types: set[str] = set()
    prev_frame = -1
    for item in events:
        if not isinstance(item, dict):
            raise ValueError('Each planned event must be a mapping')
        basis = item.get('timing_basis', TIMING_BASIS)
        if basis != TIMING_BASIS:
            raise ValueError('Dry-run recipes record planned timing only; never mark a planned event as measured')
        etype = item.get('event_type')
        if not isinstance(etype, str) or not _ID_RE.fullmatch(etype):
            raise ValueError(f'Invalid event_type: {etype!r}')
        if etype in seen_types:
            raise ValueError(f'Duplicate event_type: {etype!r}')
        frame = item.get('planned_frame_zero_based')
        if not _is_strict_int(frame) or frame < 0 or frame >= total_frames:
            raise ValueError(f'planned_frame_zero_based out of range [0, {total_frames - 1}]: {frame!r}')
        if frame < prev_frame:
            raise ValueError('planned_events must be sorted in non-decreasing frame order')
        seen_types.add(etype)
        prev_frame = frame
        normalized.append(
            {
                'event_type': etype,
                'planned_frame_zero_based': frame,
                'planned_time_s': round(frame / float(fps), 6),
                'timing_basis': TIMING_BASIS,
            }
        )
    missing_req = [t for t in _REQUIRED_EVENT_TYPES if t not in seen_types]
    if missing_req:
        raise ValueError(f'planned_events missing required event types: {missing_req}')
    return normalized


def _default_planned_events_for_timing(fps: int, total_frames: int) -> list[dict[str, Any]]:
    """Scale canonical default planned events cleanly when a researcher picks a non-30 FPS."""
    if fps == DEFAULT_FPS and total_frames == 120:
        return [dict(ev) for ev in DEFAULT_PLANNED_EVENTS]
    fractions = (
        ('onset', 0.0),
        ('reach_start', 0.25),
        ('first_contact', 0.50),
        ('lift', 0.60),
        ('release', 0.80),
        ('end', 1.0),
    )
    out: list[dict[str, Any]] = []
    for etype, frac in fractions:
        frame = (total_frames - 1) if etype == 'end' else min(total_frames - 1, int(round(frac * total_frames)))
        out.append({'event_type': etype, 'planned_frame_zero_based': frame})
    return out


def _resolve_environment_fps_audit(
    env_ids: list[str],
    recipe_fps: int,
    environment_fps: dict[str, int] | None,
    fps_policy: str,
) -> tuple[dict[str, int], list[dict[str, Any]]]:
    """Validate recipe FPS against registered or explicitly declared environment frame rates."""
    if fps_policy not in ('strict', 'explicit_override'):
        raise ValueError(f'Invalid fps_policy {fps_policy!r}; expected "strict" or "explicit_override"')

    resolved_env_fps: dict[str, int] = {}
    try:
        from .environments.registry import default_registry as _default_registry
        reg = _default_registry()
    except ImportError:
        reg = None

    if environment_fps is not None:
        if not isinstance(environment_fps, dict):
            raise ValueError('environment_fps must be a mapping of environment_id -> integer FPS')
        for k, v in environment_fps.items():
            if not _is_strict_int(v) or not (1 <= v <= 240):
                raise ValueError(f'Invalid environment_fps for {k!r}: {v!r}')
            resolved_env_fps[str(k)] = int(v)

    for eid in env_ids:
        if eid not in resolved_env_fps and reg is not None and reg.has(eid):
            resolved_env_fps[eid] = int(reg.get(eid)['native_fps'])

    departures: list[dict[str, Any]] = []
    for eid in env_ids:
        if eid not in resolved_env_fps:
            continue
        native_fps = resolved_env_fps[eid]
        if native_fps != recipe_fps:
            if fps_policy == 'strict':
                raise ValueError(
                    f'Frame-rate mismatch for environment {eid!r}: environment native FPS is {native_fps}, '
                    f'but recipe requested {recipe_fps} FPS. Set --fps {native_fps} or pass '
                    'fps_policy="explicit_override" to record the departure explicitly without silent timing changes.'
                )
            departures.append(
                {
                    'environment': eid,
                    'environment_native_fps': native_fps,
                    'requested_recipe_fps': recipe_fps,
                    'policy': fps_policy,
                    'note': 'Explicit FPS override recorded; planned frame indices target requested_recipe_fps.',
                }
            )
    return resolved_env_fps, departures


def default_recipe_spec(
    *,
    actors: tuple[str, ...] | list[str] = DEFAULT_ACTORS,
    environments: tuple[str, ...] | list[str] = DEFAULT_ENVIRONMENTS,
    props: tuple[str, ...] | list[str] = DEFAULT_PROPS,
    seed: int = DEFAULT_SEED,
    repeats: int = 1,
    duration_s: float = DEFAULT_DURATION_S,
    fps: int = DEFAULT_FPS,
    camera: dict[str, Any] | None = None,
    lighting: dict[str, Any] | None = None,
    motion: dict[str, Any] | None = None,
    planned_events: list[dict[str, Any]] | tuple[dict[str, Any], ...] | None = None,
    assets: dict[str, dict[str, str]] | None = None,
    environment_fps: dict[str, int] | None = None,
    fps_policy: str = 'strict',
) -> dict[str, Any]:
    """Build and validate a canonical non-visual experiment recipe specification."""
    if not _is_strict_int(seed):
        raise ValueError('seed must be an integer')
    if not _is_strict_int(repeats) or not (1 <= repeats <= 100):
        raise ValueError('repeats must be an integer between 1 and 100')
    if not _is_strict_int(fps) or not (1 <= fps <= 240):
        raise ValueError('fps must be an integer between 1 and 240')
    if not _is_finite_number(duration_s) or float(duration_s) <= 0.0:
        raise ValueError('duration_s must be a positive finite number')

    duration_f = float(duration_s)
    total_frames = int(round(duration_f * fps))
    if total_frames < 2 or abs(total_frames / float(fps) - duration_f) > 1e-6:
        raise ValueError('duration_s * fps must equal an exact integer frame count >= 2')

    actor_ids = _validate_id_list(list(actors), 'actors')
    env_ids = _validate_id_list(list(environments), 'environments')
    prop_ids = _validate_id_list(list(props), 'props')

    cam_cfg = copy.deepcopy(DEFAULT_CAMERA if camera is None else camera)
    light_cfg = copy.deepcopy(DEFAULT_LIGHTING if lighting is None else lighting)
    motion_cfg = copy.deepcopy(DEFAULT_MOTION if motion is None else motion)
    for cfg, name in ((cam_cfg, 'camera'), (light_cfg, 'lighting'), (motion_cfg, 'motion')):
        if not isinstance(cfg, dict) or not cfg:
            raise ValueError(f'{name} must be a non-empty mapping')
    if not isinstance(cam_cfg.get('id'), str) or not _ID_RE.fullmatch(cam_cfg['id']):
        raise ValueError('camera.id must be a valid identifier')
    if not isinstance(light_cfg.get('id'), str) or not _ID_RE.fullmatch(light_cfg['id']):
        raise ValueError('lighting.id must be a valid identifier')
    if not isinstance(motion_cfg.get('clip'), str) or not _ID_RE.fullmatch(motion_cfg['clip']):
        raise ValueError('motion.clip must be a valid identifier')

    raw_events = (
        _default_planned_events_for_timing(fps, total_frames)
        if planned_events is None
        else planned_events
    )
    events_norm = _validate_planned_events(
        raw_events,
        fps=fps,
        total_frames=total_frames,
    )
    resolved_env_fps, fps_departures = _resolve_environment_fps_audit(
        env_ids,
        fps,
        environment_fps,
        fps_policy,
    )

    spec = {
        'schema': SCHEMA_VERSION,
        'recipe_type': 'nonvisual_factorial_dry_run',
        'timing_basis': TIMING_BASIS,
        'seed': seed,
        'repeats': repeats,
        'factors': {
            'actors': actor_ids,
            'environments': env_ids,
            'props': prop_ids,
        },
        'fixed': {
            'camera': cam_cfg,
            'lighting': light_cfg,
            'duration_s': round(duration_f, 6),
            'fps': fps,
            'total_frames': total_frames,
            'frame_index_base': 0,
            'motion': motion_cfg,
            'planned_events': events_norm,
        },
        'fps_validation': {
            'policy': fps_policy,
            'environment_fps': resolved_env_fps,
            'departures': fps_departures,
        },
        'assets': copy.deepcopy(assets) if assets is not None else {},
        'notes': [
            'Dry-run planning output only. No renderer or motion engine was invoked.',
            'All event frames and times are planned targets using zero-based frames and seconds; they are not measured from evaluated geometry.',
            'Changing prop identity (for example apple versus orange) also alters visual colour and shape.',
        ],
    }
    return spec


def load_recipe_spec(path: str | Path) -> dict[str, Any]:
    """Load and validate an experiment recipe specification from a JSON file."""
    raw = json.loads(Path(path).read_text(encoding='utf-8'))
    if not isinstance(raw, dict):
        raise ValueError('Recipe JSON root must be an object')
    if raw.get('timing_basis', TIMING_BASIS) != TIMING_BASIS:
        raise ValueError('Dry-run recipes record planned timing only; never mark timing_basis as measured')
    factors = raw.get('factors', {})
    fixed = raw.get('fixed', {})
    if not isinstance(factors, dict) or not isinstance(fixed, dict):
        raise ValueError('Recipe JSON must contain object keys factors and fixed')
    fps_val_raw = raw.get('fps_validation') if isinstance(raw.get('fps_validation'), dict) else {}
    return default_recipe_spec(
        actors=factors.get('actors', DEFAULT_ACTORS),
        environments=factors.get('environments', DEFAULT_ENVIRONMENTS),
        props=factors.get('props', DEFAULT_PROPS),
        seed=raw.get('seed', DEFAULT_SEED),
        repeats=raw.get('repeats', 1),
        duration_s=fixed.get('duration_s', DEFAULT_DURATION_S),
        fps=fixed.get('fps', DEFAULT_FPS),
        camera=fixed.get('camera'),
        lighting=fixed.get('lighting'),
        motion=fixed.get('motion'),
        planned_events=fixed.get('planned_events'),
        assets=raw.get('assets'),
        environment_fps=fps_val_raw.get('environment_fps'),
        fps_policy=fps_val_raw.get('policy', 'strict'),
    )


def expand_conditions(spec: dict[str, Any]) -> list[dict[str, Any]]:
    """Expand the factorial design into deterministic conditions with stable IDs and content hashes."""
    factors = spec['factors']
    fixed = spec['fixed']
    events_by_type = {ev['event_type']: ev for ev in fixed['planned_events']}

    combos = list(itertools.product(factors['actors'], factors['environments'], factors['props']))
    width = max(2, len(str(len(combos))))
    conditions: list[dict[str, Any]] = []

    for idx, (actor, env, prop) in enumerate(combos, start=1):
        condition_id = f'C{idx:0{width}d}'
        condition_key = f'{actor}__{env}__{prop}'
        core = {
            'actor': actor,
            'environment': env,
            'prop': prop,
            'camera': fixed['camera'],
            'lighting': fixed['lighting'],
            'duration_s': fixed['duration_s'],
            'fps': fixed['fps'],
            'total_frames': fixed['total_frames'],
            'motion': fixed['motion'],
            'planned_events': fixed['planned_events'],
            'timing_basis': TIMING_BASIS,
        }
        cond = {
            'condition_id': condition_id,
            'condition_key': condition_key,
            'condition_hash': _canonical_hash(core)[:16],
            **copy.deepcopy(core),
            'planned_onset_frame_zero_based': events_by_type['onset']['planned_frame_zero_based'],
            'planned_onset_s': events_by_type['onset']['planned_time_s'],
            'planned_contact_frame_zero_based': events_by_type['first_contact']['planned_frame_zero_based'],
            'planned_contact_s': events_by_type['first_contact']['planned_time_s'],
            'planned_end_frame_zero_based': events_by_type['end']['planned_frame_zero_based'],
            'planned_end_s': events_by_type['end']['planned_time_s'],
            'status': 'planned',
        }
        conditions.append(cond)
    return conditions


def compute_controlled_differences(conditions: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Verify and document every single-factor matched pair across the factorial cube."""
    factor_keys = ('actor', 'environment', 'prop')
    fixed_keys = ('camera', 'lighting', 'duration_s', 'fps', 'total_frames', 'motion', 'planned_events', 'timing_basis')
    pairs: list[dict[str, Any]] = []

    for i in range(len(conditions)):
        for j in range(i + 1, len(conditions)):
            a, b = conditions[i], conditions[j]
            diff_factors = [k for k in factor_keys if a[k] != b[k]]
            if len(diff_factors) != 1:
                continue
            uncontrolled = [k for k in fixed_keys if a[k] != b[k]]
            if uncontrolled:
                raise ValueError(
                    f"Uncontrolled difference between {a['condition_id']} and {b['condition_id']}: {uncontrolled}"
                )
            varied = diff_factors[0]
            held = [k for k in factor_keys if k != varied] + list(fixed_keys)
            pairs.append(
                {
                    'pair_id': f"{a['condition_id']}__vs__{b['condition_id']}",
                    'condition_a': a['condition_id'],
                    'condition_b': b['condition_id'],
                    'varied_factor': varied,
                    'levels': [a[varied], b[varied]],
                    'held_constant': held,
                    'uncontrolled_differences': [],
                    'confound_note': _FACTOR_CONFOUND_NOTES[varied],
                }
            )
    return pairs


def build_presentation_schedule(
    conditions: list[dict[str, Any]],
    seed: int = DEFAULT_SEED,
    repeats: int = 1,
) -> list[dict[str, Any]]:
    """Create a repeatable, seeded presentation order across all conditions without touching global RNG."""
    if not _is_strict_int(seed):
        raise ValueError('seed must be an integer')
    if not _is_strict_int(repeats) or not (1 <= repeats <= 100):
        raise ValueError('repeats must be an integer between 1 and 100')

    rng = random.Random(seed)
    trials: list[dict[str, Any]] = []
    trial_index = 0
    for block_index in range(repeats):
        block = list(conditions)
        rng.shuffle(block)
        for cond in block:
            trials.append(
                {
                    'trial_index': trial_index,
                    'presentation_order': trial_index + 1,
                    'block_index': block_index,
                    'seed': seed,
                    'condition_id': cond['condition_id'],
                    'condition_key': cond['condition_key'],
                    'condition_hash': cond['condition_hash'],
                    'actor': cond['actor'],
                    'environment': cond['environment'],
                    'prop': cond['prop'],
                    'action': cond['motion']['clip'],
                    'camera': cond['camera']['id'],
                    'lighting': cond['lighting']['id'],
                    'duration_s': cond['duration_s'],
                    'fps': cond['fps'],
                    'total_frames': cond['total_frames'],
                    'planned_onset_frame_zero_based': cond['planned_onset_frame_zero_based'],
                    'planned_onset_s': cond['planned_onset_s'],
                    'planned_contact_frame_zero_based': cond['planned_contact_frame_zero_based'],
                    'planned_contact_s': cond['planned_contact_s'],
                    'planned_end_frame_zero_based': cond['planned_end_frame_zero_based'],
                    'planned_end_s': cond['planned_end_s'],
                    'planned_events': copy.deepcopy(cond['planned_events']),
                    'timing_basis': TIMING_BASIS,
                    'status': 'planned',
                }
            )
            trial_index += 1
    return trials


def _safe_resolve_under(root: Path, rel_path: str) -> Path:
    candidate = Path(rel_path)
    if candidate.is_absolute():
        raise ValueError(f'Asset path must be relative to asset_root: {rel_path!r}')
    resolved_root = root.resolve()
    resolved = (resolved_root / candidate).resolve()
    if resolved != resolved_root and resolved_root not in resolved.parents:
        raise ValueError(f'Asset path escapes asset_root: {rel_path!r}')
    return resolved


def check_assets(
    spec: dict[str, Any],
    asset_root: str | Path | None = None,
    *,
    inspect_glb: bool = False,
) -> dict[str, Any]:
    """Check presence of actor, environment and prop assets without requiring private files to exist."""
    factors = spec['factors']
    explicit = spec.get('assets') or {}
    if not isinstance(explicit, dict):
        raise ValueError('spec.assets must be a mapping')

    defaults_by_kind = (
        ('actor', factors['actors'], 'actors', '.glb'),
        ('environment', factors['environments'], 'environments', '.blend'),
        ('prop', factors['props'], 'props', '.glb'),
    )
    root_path = Path(asset_root).resolve() if asset_root is not None else None

    present: list[dict[str, Any]] = []
    missing: list[dict[str, Any]] = []
    warnings: list[str] = []

    for kind, ids, folder_name, ext in defaults_by_kind:
        kind_map = explicit.get(folder_name, {})
        if not isinstance(kind_map, dict):
            raise ValueError(f'spec.assets[{folder_name!r}] must be a mapping')
        for item_id in ids:
            rel_path = kind_map.get(item_id, f'{folder_name}/{item_id}{ext}')
            if not isinstance(rel_path, str) or not rel_path.strip():
                raise ValueError(f'Invalid asset path for {kind} {item_id!r}')
            if root_path is None:
                missing.append(
                    {
                        'kind': kind,
                        'id': item_id,
                        'expected_relative_path': rel_path,
                        'reason': 'No asset_root supplied (dry-run without local assets)',
                    }
                )
                continue

            resolved = _safe_resolve_under(root_path, rel_path)
            if not resolved.is_file():
                missing.append(
                    {
                        'kind': kind,
                        'id': item_id,
                        'expected_relative_path': rel_path,
                        'reason': 'File not found under asset_root',
                    }
                )
                continue

            entry: dict[str, Any] = {
                'kind': kind,
                'id': item_id,
                'relative_path': rel_path,
                'size_bytes': resolved.stat().st_size,
            }
            if inspect_glb and kind == 'actor' and resolved.suffix.lower() == '.glb':
                try:
                    from . import portable as _portable
                except ImportError:
                    import portable as _portable  # type: ignore[no-redef]
                try:
                    doc, _ = _portable.load_glb(resolved)
                    inv = _portable.inspect(doc)
                    entry['glb_inventory'] = inv
                    if inv['missing_landmarks']:
                        warnings.append(
                            f"Actor {item_id} missing required landmarks: {inv['missing_landmarks']}"
                        )
                    target_clip = spec['fixed']['motion']['clip']
                    if target_clip not in inv['clips']:
                        warnings.append(
                            f"Actor {item_id} does not embed planned clip {target_clip!r}"
                        )
                except Exception as exc:
                    warnings.append(f'Actor {item_id} GLB inspection failed: {exc}')
            present.append(entry)

    return {
        'asset_root_supplied': root_path is not None,
        'required_count': len(present) + len(missing),
        'present_count': len(present),
        'missing_count': len(missing),
        'ready_to_render': len(missing) == 0 and len(warnings) == 0,
        'present': present,
        'missing': missing,
        'warnings': warnings,
    }


TRIAL_CSV_COLUMNS = (
    'trial_index',
    'presentation_order',
    'block_index',
    'seed',
    'condition_id',
    'condition_key',
    'condition_hash',
    'actor',
    'environment',
    'prop',
    'action',
    'camera',
    'lighting',
    'duration_s',
    'fps',
    'total_frames',
    'planned_onset_frame_zero_based',
    'planned_onset_s',
    'planned_contact_frame_zero_based',
    'planned_contact_s',
    'planned_end_frame_zero_based',
    'planned_end_s',
    'timing_basis',
    'status',
)


def render_trials_csv(trials: list[dict[str, Any]]) -> str:
    """Serialize the seeded trial schedule into a deterministic UTF-8 CSV string."""
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(TRIAL_CSV_COLUMNS), extrasaction='ignore', lineterminator='\n')
    writer.writeheader()
    for row in trials:
        writer.writerow(row)
    return buf.getvalue()


PLANNED_EVENTS_TSV_COLUMNS = (
    'onset',
    'duration',
    'trial_index',
    'presentation_order',
    'condition_id',
    'condition_key',
    'event_type',
    'planned_frame_zero_based',
    'planned_time_s',
    'fps',
    'timing_basis',
    'actor',
    'environment',
    'prop',
)


def render_planned_events_tsv(trials: list[dict[str, Any]]) -> str:
    """Serialize planned zero-based frame/second events into a deterministic tab-separated table.

    Every row explicitly carries ``timing_basis = planned`` and never claims measured contact timing.
    """
    buf = io.StringIO()
    writer = csv.DictWriter(
        buf,
        fieldnames=list(PLANNED_EVENTS_TSV_COLUMNS),
        delimiter='\t',
        extrasaction='ignore',
        lineterminator='\n',
    )
    writer.writeheader()
    for trial in trials:
        events = trial['planned_events']
        for idx, ev in enumerate(events):
            if ev.get('timing_basis') != TIMING_BASIS:
                raise ValueError('Planned events TSV may only contain planned timings')
            onset_s = ev['planned_time_s']
            if idx + 1 < len(events):
                dur_s = round(events[idx + 1]['planned_time_s'] - onset_s, 6)
            else:
                dur_s = round(max(0.0, trial['duration_s'] - onset_s), 6)
            writer.writerow(
                {
                    'onset': f'{onset_s:.6f}',
                    'duration': f'{dur_s:.6f}',
                    'trial_index': trial['trial_index'],
                    'presentation_order': trial['presentation_order'],
                    'condition_id': trial['condition_id'],
                    'condition_key': trial['condition_key'],
                    'event_type': ev['event_type'],
                    'planned_frame_zero_based': ev['planned_frame_zero_based'],
                    'planned_time_s': f'{onset_s:.6f}',
                    'fps': trial['fps'],
                    'timing_basis': TIMING_BASIS,
                    'actor': trial['actor'],
                    'environment': trial['environment'],
                    'prop': trial['prop'],
                }
            )
    return buf.getvalue()


def run_dry_run(
    spec: dict[str, Any] | None = None,
    *,
    asset_root: str | Path | None = None,
    inspect_glb: bool = False,
) -> dict[str, Any]:
    """Run a complete non-visual experiment dry run in memory (zero rendering, zero private assets required)."""
    fps_val_in = spec.get('fps_validation') if isinstance(spec, dict) and isinstance(spec.get('fps_validation'), dict) else {}
    validated = default_recipe_spec() if spec is None else default_recipe_spec(
        actors=spec['factors']['actors'],
        environments=spec['factors']['environments'],
        props=spec['factors']['props'],
        seed=spec['seed'],
        repeats=spec['repeats'],
        duration_s=spec['fixed']['duration_s'],
        fps=spec['fixed']['fps'],
        camera=spec['fixed']['camera'],
        lighting=spec['fixed']['lighting'],
        motion=spec['fixed']['motion'],
        planned_events=spec['fixed']['planned_events'],
        assets=spec.get('assets'),
        environment_fps=fps_val_in.get('environment_fps'),
        fps_policy=fps_val_in.get('policy', 'strict'),
    )
    conditions = expand_conditions(validated)
    differences = compute_controlled_differences(conditions)
    trials = build_presentation_schedule(conditions, seed=validated['seed'], repeats=validated['repeats'])
    asset_report = check_assets(validated, asset_root=asset_root, inspect_glb=inspect_glb)

    recipe_payload = {
        **validated,
        'condition_count': len(conditions),
        'trial_count': len(trials),
        'matched_pair_count': len(differences),
        'conditions': conditions,
        'controlled_differences': differences,
        'presentation_schedule': [
            {k: v for k, v in t.items() if k != 'planned_events'} for t in trials
        ],
        'asset_report': asset_report,
    }
    recipe_payload['recipe_sha256'] = _canonical_hash(
        {
            'factors': validated['factors'],
            'fixed': validated['fixed'],
            'seed': validated['seed'],
            'repeats': validated['repeats'],
            'conditions': conditions,
        }
    )

    return {
        'recipe': recipe_payload,
        'trials_csv': render_trials_csv(trials),
        'planned_events_tsv': render_planned_events_tsv(trials),
    }


def _write_text_safe(path: Path, text: str, *, overwrite: bool) -> None:
    if path.exists() and not overwrite:
        raise FileExistsError(f'Output file already exists: {path}')
    tmp = path.with_name(f'.{path.name}.{uuid.uuid4().hex[:8]}.tmp')
    try:
        tmp.write_text(text, encoding='utf-8', newline='\n')
        if overwrite:
            tmp.replace(path)
        else:
            try:
                os.link(tmp, path)
            except OSError as exc:
                if path.exists():
                    raise FileExistsError(f'Output file already exists: {path}') from exc
                with path.open('x', encoding='utf-8', newline='\n') as fh:
                    fh.write(text)
    finally:
        if tmp.exists():
            try:
                tmp.unlink()
            except OSError:
                pass


def write_dry_run(result: dict[str, Any], output_dir: str | Path, *, overwrite: bool = False) -> dict[str, Path]:
    """Write recipe.json, trials.csv and planned_events.tsv into output_dir without clobbering existing files."""
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    recipe_path = out / 'recipe.json'
    csv_path = out / 'trials.csv'
    tsv_path = out / 'planned_events.tsv'

    if not overwrite:
        for candidate in (recipe_path, csv_path, tsv_path):
            if candidate.exists():
                raise FileExistsError(f'Refusing to overwrite existing output: {candidate}')

    recipe_text = json.dumps(result['recipe'], indent=2, allow_nan=False) + '\n'
    _write_text_safe(recipe_path, recipe_text, overwrite=overwrite)
    _write_text_safe(csv_path, result['trials_csv'], overwrite=overwrite)
    _write_text_safe(tsv_path, result['planned_events_tsv'], overwrite=overwrite)
    return {'recipe': recipe_path, 'trials_csv': csv_path, 'planned_events_tsv': tsv_path}


def _parse_csv_ids(raw: str) -> list[str]:
    return [part.strip() for part in raw.split(',') if part.strip()]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog='experiment',
        description='Generate a non-visual 2x2x2 factorial experiment recipe and dry-run trial tables (no rendering).',
    )
    parser.add_argument('--recipe', type=Path, default=None, help='Optional input recipe JSON file.')
    parser.add_argument('--actors', type=str, default=','.join(DEFAULT_ACTORS), help='Comma-separated actor IDs (default: C1,C2).')
    parser.add_argument('--environments', type=str, default=','.join(DEFAULT_ENVIRONMENTS), help='Comma-separated environment IDs (default: E1,E2).')
    parser.add_argument('--props', type=str, default=','.join(DEFAULT_PROPS), help='Comma-separated prop IDs (default: apple,orange).')
    parser.add_argument('--seed', type=int, default=DEFAULT_SEED, help='Seed for deterministic presentation order (default: 42).')
    parser.add_argument('--repeats', type=int, default=1, help='Number of randomized blocks across all conditions (default: 1).')
    parser.add_argument('--duration', type=float, default=DEFAULT_DURATION_S, help='Fixed clip duration in seconds (default: 4.0).')
    parser.add_argument('--fps', type=int, default=DEFAULT_FPS, help='Fixed frame rate (default: 30).')
    parser.add_argument('--asset-root', type=Path, default=None, help='Optional asset root directory to check file availability.')
    parser.add_argument('--inspect-glb', action='store_true', help='Inspect any present actor GLB files for landmarks and planned clip.')
    parser.add_argument('--output', type=Path, required=True, help='Output directory for recipe.json, trials.csv and planned_events.tsv.')
    parser.add_argument('--overwrite', action='store_true', help='Allow replacing existing files in --output.')
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.recipe is not None:
        spec = load_recipe_spec(args.recipe)
    else:
        spec = default_recipe_spec(
            actors=_parse_csv_ids(args.actors),
            environments=_parse_csv_ids(args.environments),
            props=_parse_csv_ids(args.props),
            seed=args.seed,
            repeats=args.repeats,
            duration_s=args.duration,
            fps=args.fps,
        )
    result = run_dry_run(spec, asset_root=args.asset_root, inspect_glb=args.inspect_glb)
    written = write_dry_run(result, args.output, overwrite=args.overwrite)
    summary = {
        'conditions': result['recipe']['condition_count'],
        'trials': result['recipe']['trial_count'],
        'matched_pairs': result['recipe']['matched_pair_count'],
        'timing_basis': result['recipe']['timing_basis'],
        'missing_assets': result['recipe']['asset_report']['missing_count'],
        'ready_to_render': result['recipe']['asset_report']['ready_to_render'],
        'outputs': {k: str(v) for k, v in written.items()},
    }
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
