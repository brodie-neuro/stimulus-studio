# Copyright 2026 Stimulus Studio contributors.
# Licensed under the Apache License, Version 2.0.
"""Unit and optional Blender integration tests for v0.4.0 props, lighting, and condition controls."""
from __future__ import annotations

import json
from pathlib import Path
import subprocess

import pytest

from stimulus_studio import cli, environments


def test_common_cc0_prop_library_has_all_ten_priority_props_with_bottom_pivots() -> None:
    expected = {'apple', 'orange', 'mug', 'glass', 'book', 'ball', 'key', 'screwdriver', 'box', 'bottle'}
    props = {p['asset']: p for p in environments.list_common_props()}
    assert expected.issubset(props.keys())
    for asset, spec in props.items():
        assert spec['license'] == 'CC0-1.0'
        assert spec['pivot'] == 'bottom_center'
        assert len(spec['dimensions_m']) == 3
        assert all(d > 0 for d in spec['dimensions_m'])

    with pytest.raises(KeyError):
        environments.get_common_prop('nonexistent_prop')


def test_hinged_and_sliding_prop_constraints_clamp_and_flag_departures() -> None:
    slide_l = environments.compute_constraint_offset({'type': 'slide_x', 'min_m': -0.80, 'max_m': 0.0}, 1.0)
    assert slide_l['translation_delta_m'] == [-0.8, 0.0, 0.0]
    assert slide_l['clamped'] is False

    hinge = environments.compute_constraint_offset({'type': 'hinge_z', 'min_deg': 0.0, 'max_deg': 90.0}, 1.5)
    assert hinge['rotation_z_deg'] == 90.0
    assert hinge['clamped'] is True

    # Environment-native props must NOT claim controls_tested=True before actual test verification
    for eid in ('R01', 'H01', 'H02', 'K01', 'L01'):
        env_props = environments.get_environment_props(eid)
        assert env_props
        assert all(p['controls_tested'] is False for p in env_props)


def test_condition_resolution_variable_isolation_and_departures() -> None:
    base_cfg = {
        'environment': 'H01',
        'seed': 42,
        'camera': {'preset': 'standard_full_body', 'resolution': [3840, 2160], 'distance_m': 3.5},
        'lighting': {'preset': 'standard', 'temperature_k': 5500},
        'props': [{'id': 'target_object', 'asset': 'apple', 'anchor': 'PROP_ANCHOR_01'}],
        'door_position': 0.0,
        'fps': 30,
    }
    res_apple = environments.resolve_condition(base_cfg)
    assert res_apple['environment'] == 'H01'
    assert res_apple['environment_native_fps'] == 24
    assert res_apple['fps'] == 30
    # Departure from native 24 FPS -> 30 FPS MUST be recorded explicitly
    assert any(d['parameter'] == 'fps' for d in res_apple['departures'])

    # Strict FPS mode rejects silent 30 vs 24 FPS mismatch
    with pytest.raises(ValueError, match='Frame-rate mismatch'):
        environments.resolve_condition(base_cfg, strict_fps=True)

    # Prop substitution (apple -> orange): ONLY 'props' changes; all other variables stay isolated
    orange_cfg = json.loads(json.dumps(base_cfg))
    orange_cfg['props'][0]['asset'] = 'orange'
    res_orange = environments.resolve_condition(orange_cfg)
    iso_prop = environments.audit_variable_isolation(res_apple, res_orange, expected_changed={'props'})
    assert iso_prop['ok'] is True, iso_prop

    # Lighting colour temperature change (5500 K -> 3200 K): ONLY 'lighting' changes
    warm_cfg = json.loads(json.dumps(base_cfg))
    warm_cfg['lighting']['temperature_k'] = 3200
    res_warm = environments.resolve_condition(warm_cfg)
    iso_light = environments.audit_variable_isolation(res_apple, res_warm, expected_changed={'lighting'})
    assert iso_light['ok'] is True, iso_light

    # Door position change (0.0 -> 0.75): ONLY door_position & door_controls change
    door_cfg = json.loads(json.dumps(base_cfg))
    door_cfg['door_position'] = 0.75
    res_door = environments.resolve_condition(door_cfg)
    iso_door = environments.audit_variable_isolation(
        res_apple, res_door, expected_changed={'door_position', 'door_controls'}
    )
    assert iso_door['ok'] is True, iso_door


def test_repeatable_randomization_and_invalid_configuration_rejection() -> None:
    cfg = {
        'environment': 'H01',
        'seed': 123,
        'fps': 24,
        'props': [
            {
                'id': 'jittered_mug',
                'asset': 'mug',
                'anchor': 'PROP_ANCHOR_01',
                'random_xy_jitter_m': 0.05,
                'random_yaw': True,
            }
        ],
    }
    r1 = environments.resolve_condition(cfg)
    r2 = environments.resolve_condition(cfg)
    assert r1['condition_sha256'] == r2['condition_sha256']
    assert r1['props'][0]['location_m'] == r2['props'][0]['location_m']
    assert r1['props'][0]['rotation_deg'] == r2['props'][0]['rotation_deg']

    cfg_other_seed = dict(cfg, seed=999)
    r3 = environments.resolve_condition(cfg_other_seed)
    assert r3['props'][0]['location_m'] != r1['props'][0]['location_m']

    # Invalid configurations must fail cleanly
    for bad in (
        {'environment': '../evil', 'fps': 24},
        {'environment': 'H01', 'lighting': {'temperature_k': 500}},
        {'environment': 'H01', 'background_clutter': 'invalid_level'},
        {'environment': 'H01', 'props': [{'id': 'p1', 'asset': 'apple'}, {'id': 'p1', 'asset': 'orange'}]},
    ):
        with pytest.raises(ValueError):
            environments.resolve_condition(bad)


def test_cli_props_and_resolve_condition_roundtrip(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(['environments', 'props', '--env-id', 'L01']) == 0
    out_props = json.loads(capsys.readouterr().out)
    assert len(out_props['common_props']) == 10
    assert len(out_props['environment_props']) == 2

    cond_in = tmp_path / 'cond.json'
    cond_out = tmp_path / 'resolved.json'
    cond_in.write_text(
        json.dumps(
            {
                'environment': 'L01',
                'seed': 7,
                'fps': 24,
                'door_position': 0.5,
                'props': [{'id': 'obj1', 'asset': 'orange', 'anchor': 'PROP_ANCHOR_01'}],
            }
        ),
        encoding='utf-8',
    )
    assert cli.main(['environments', 'resolve-condition', str(cond_in), '--output', str(cond_out)]) == 0
    stdout_resolved = json.loads(capsys.readouterr().out)
    file_resolved = json.loads(cond_out.read_text(encoding='utf-8'))
    assert stdout_resolved == file_resolved
    assert file_resolved['departures'] == []


def test_optional_blender_procedural_environment_roundtrip(tmp_path: Path) -> None:
    """Optional real Blender integration test using a tiny procedural environment.

    Runs automatically whenever Blender 4.5+ is available locally; skips cleanly in pure-Python CI.
    """
    repo_root = Path(__file__).resolve().parents[1]
    ws_hint = repo_root.parents[1] if len(repo_root.parents) >= 2 else repo_root
    bl = environments.detect_blender(search_roots=[repo_root, ws_hint])
    if not bl['found']:
        pytest.skip('Blender not installed in this environment (optional integration test)')

    # 1. Build a tiny synthetic procedural .blend with a floor, a sliding door, and a light
    src_blend = tmp_path / 'synthetic_env.blend'
    build_code = (
        'import bpy, bmesh\n'
        'bpy.ops.wm.read_factory_settings(use_empty=True)\n'
        'bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)\n'
        'for v in bm.verts: v.co.x *= 6.0; v.co.y *= 6.0; v.co.z = (v.co.z - 0.5) * 0.1\n'
        'me = bpy.data.meshes.new("Floor"); bm.to_mesh(me); bm.free()\n'
        'fl = bpy.data.objects.new("Floor", me); bpy.context.scene.collection.objects.link(fl)\n'
        'bm2 = bmesh.new(); bmesh.ops.create_cube(bm2, size=1.0)\n'
        'for v in bm2.verts: v.co.x *= 0.8; v.co.y *= 0.05; v.co.z = (v.co.z + 0.5) * 2.2\n'
        'me2 = bpy.data.meshes.new("DoorL"); bm2.to_mesh(me2); bm2.free()\n'
        'dl = bpy.data.objects.new("Elevator | door L", me2); dl.location = (-0.4, -2.45, 0.0)\n'
        'bpy.context.scene.collection.objects.link(dl)\n'
        'ld = bpy.data.lights.new("Key", "AREA"); ld.energy = 100.0\n'
        'lo = bpy.data.objects.new("Key", ld); lo.location = (0, 0, 2.8); bpy.context.scene.collection.objects.link(lo)\n'
        'bpy.context.scene.render.fps = 24\n'
        f'bpy.ops.wm.save_as_mainfile(filepath={str(src_blend)!r})\n'
    )
    proc_build = subprocess.run(
        [bl['executable'], '--background', '--factory-startup', '--disable-autoexec', '--python-exit-code', '1', '--python-expr', build_code],
        capture_output=True, text=True, timeout=60,
    )
    assert proc_build.returncode == 0, proc_build.stderr

    # 2. Standardize it with scripts/standardize_environment.py
    std_blend = tmp_path / 'std_L01.blend'
    std_meta = tmp_path / 'std_L01_meta.json'
    proc_std = subprocess.run(
        [
            bl['executable'], '--background', '--factory-startup', '--disable-autoexec', '--python-exit-code', '1',
            '-P', str(repo_root / 'scripts' / 'standardize_environment.py'), '--',
            '--env-id', 'L01', '--blend', str(src_blend), '--out-blend', str(std_blend), '--out-meta', str(std_meta),
        ],
        capture_output=True, text=True, timeout=60,
    )
    assert proc_std.returncode == 0, proc_std.stderr
    meta = json.loads(std_meta.read_text(encoding='utf-8'))
    assert meta['staging_clearance']['ok'] is True
    assert meta['armature_count'] == 0

    # 3. Apply a condition (spawn orange on floor, open sliding door 50%, insert generic proxy) & re-import
    cond_file = tmp_path / 'cond.json'
    cond_file.write_text(
        json.dumps(
            {
                'environment': 'L01',
                'seed': 42,
                'fps': 24,
                'door_position': 0.5,
                'lighting': {'preset': 'standard', 'temperature_k': 4800, 'intensity_scale': 1.2},
                'props': [{'id': 'target', 'asset': 'orange', 'location_m': [0.5, -0.5, 0.0]}],
            }
        ),
        encoding='utf-8',
    )
    cond_blend = tmp_path / 'applied_L01.blend'
    cond_rep = tmp_path / 'applied_report.json'
    proc_app = subprocess.run(
        [
            bl['executable'], '--background', '--factory-startup', '--disable-autoexec', '--python-exit-code', '1',
            '-P', str(repo_root / 'scripts' / 'apply_condition.py'), '--',
            '--blend', str(std_blend), '--condition', str(cond_file),
            '--out-blend', str(cond_blend), '--out-report', str(cond_rep), '--insert-proxy-actor',
        ],
        capture_output=True, text=True, timeout=60,
    )
    assert proc_app.returncode == 0, proc_app.stderr
    rep = json.loads(cond_rep.read_text(encoding='utf-8'))
    exec_rep = rep['execution']
    assert exec_rep['ok'] is True
    assert exec_rep['proxy_inserted'] is True
    assert exec_rep['spawned_props'][0]['world_z_min_m'] == pytest.approx(0.0, abs=0.002)
    door_l = next(d for d in exec_rep['tested_doors'] if d['semantic_id'] == 'PROP_L01_LIFT_DOOR_L')
    assert door_l['controls_tested'] is True
    assert door_l['moved_m'] == pytest.approx(0.4, abs=0.005)
