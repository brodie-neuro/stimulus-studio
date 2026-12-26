"""Unit tests for stimulus_studio.experiment (2x2x2 factorial recipe & non-visual dry run)."""
from __future__ import annotations

import csv
import io
import json
import math
from pathlib import Path

import pytest

from stimulus_studio import experiment
from tests.conftest import build_synthetic_glb


def test_default_2x2x2_conditions_and_controlled_differences():
    res = experiment.run_dry_run()
    recipe = res['recipe']
    assert recipe['condition_count'] == 8
    assert recipe['trial_count'] == 8
    assert recipe['matched_pair_count'] == 12
    assert recipe['timing_basis'] == 'planned'
    assert recipe['asset_report']['missing_count'] == 6
    assert recipe['asset_report']['ready_to_render'] is False

    ids = [c['condition_id'] for c in recipe['conditions']]
    assert ids == [f'C0{i}' for i in range(1, 9)]

    combos = {(c['actor'], c['environment'], c['prop']) for c in recipe['conditions']}
    assert combos == {
        ('C1', 'E1', 'apple'), ('C1', 'E1', 'orange'),
        ('C1', 'E2', 'apple'), ('C1', 'E2', 'orange'),
        ('C2', 'E1', 'apple'), ('C2', 'E1', 'orange'),
        ('C2', 'E2', 'apple'), ('C2', 'E2', 'orange'),
    }

    by_factor = {'actor': 0, 'environment': 0, 'prop': 0}
    for pair in recipe['controlled_differences']:
        by_factor[pair['varied_factor']] += 1
        assert pair['uncontrolled_differences'] == []
        assert pair['confound_note']
    assert by_factor == {'actor': 4, 'environment': 4, 'prop': 4}


def test_seeded_presentation_order_and_zero_based_timing_tables(tmp_path: Path):
    r1 = experiment.run_dry_run(experiment.default_recipe_spec(seed=42, repeats=2))
    r2 = experiment.run_dry_run(experiment.default_recipe_spec(seed=42, repeats=2))
    r3 = experiment.run_dry_run(experiment.default_recipe_spec(seed=7, repeats=2))

    assert r1['trials_csv'] == r2['trials_csv']
    assert r1['planned_events_tsv'] == r2['planned_events_tsv']
    assert r1['recipe']['recipe_sha256'] == r2['recipe']['recipe_sha256']
    assert r1['trials_csv'] != r3['trials_csv']

    csv_rows = list(csv.DictReader(io.StringIO(r1['trials_csv'])))
    assert len(csv_rows) == 16
    assert [int(r['trial_index']) for r in csv_rows] == list(range(16))
    # Each block of 8 must contain every condition C01..C08 exactly once
    assert {r['condition_id'] for r in csv_rows[:8]} == {f'C0{i}' for i in range(1, 9)}
    assert {r['condition_id'] for r in csv_rows[8:]} == {f'C0{i}' for i in range(1, 9)}

    assert 'measured' not in r1['planned_events_tsv'].lower()
    tsv_rows = list(csv.DictReader(io.StringIO(r1['planned_events_tsv']), delimiter='\t'))
    assert len(tsv_rows) == 16 * 6
    for row in tsv_rows:
        assert row['timing_basis'] == 'planned'
        frame = int(row['planned_frame_zero_based'])
        fps = int(row['fps'])
        assert 0 <= frame < 120
        assert math.isclose(float(row['planned_time_s']), frame / fps, abs_tol=1e-6)

    written = experiment.write_dry_run(r1, tmp_path / 'out')
    assert all(p.is_file() for p in written.values())
    with pytest.raises(FileExistsError):
        experiment.write_dry_run(r1, tmp_path / 'out', overwrite=False)


def test_never_allows_measured_timing_basis(tmp_path: Path):
    spec = experiment.default_recipe_spec()
    spec['timing_basis'] = 'measured'
    p = tmp_path / 'measured.json'
    p.write_text(json.dumps(spec), encoding='utf-8')
    with pytest.raises(ValueError, match='never mark'):
        experiment.load_recipe_spec(p)

    bad_events = [
        {'event_type': 'onset', 'planned_frame_zero_based': 0, 'timing_basis': 'planned'},
        {'event_type': 'first_contact', 'planned_frame_zero_based': 60, 'timing_basis': 'measured'},
        {'event_type': 'end', 'planned_frame_zero_based': 119, 'timing_basis': 'planned'},
    ]
    with pytest.raises(ValueError, match='never mark'):
        experiment.default_recipe_spec(planned_events=bad_events)


def test_asset_checker_with_synthetic_assets_and_path_safety(tmp_path: Path):
    asset_root = tmp_path / 'assets'
    (asset_root / 'actors').mkdir(parents=True)
    (asset_root / 'environments').mkdir(parents=True)
    (asset_root / 'props').mkdir(parents=True)

    build_synthetic_glb(asset_root / 'actors' / 'C1.glb', clips=('pick_and_replace',))
    build_synthetic_glb(asset_root / 'actors' / 'C2.glb', clips=('Idle_Stance',))
    (asset_root / 'environments' / 'E1.blend').write_bytes(b'STUB')
    (asset_root / 'environments' / 'E2.blend').write_bytes(b'STUB')
    (asset_root / 'props' / 'apple.glb').write_bytes(b'STUB')
    (asset_root / 'props' / 'orange.glb').write_bytes(b'STUB')

    res = experiment.run_dry_run(experiment.default_recipe_spec(), asset_root=asset_root, inspect_glb=True)
    rep = res['recipe']['asset_report']
    assert rep['present_count'] == 6
    assert rep['missing_count'] == 0
    assert rep['ready_to_render'] is False
    assert any('C2' in w and 'pick_and_replace' in w for w in rep['warnings'])

    build_synthetic_glb(asset_root / 'actors' / 'C2.glb', clips=('pick_and_replace',))
    res_ready = experiment.run_dry_run(experiment.default_recipe_spec(), asset_root=asset_root, inspect_glb=True)
    assert res_ready['recipe']['asset_report']['ready_to_render'] is True

    traversal_spec = experiment.default_recipe_spec(assets={'actors': {'C1': '../../escape.glb'}})
    with pytest.raises(ValueError, match='escapes asset_root'):
        experiment.run_dry_run(traversal_spec, asset_root=asset_root)
