"""End-to-end CLI tests for stimulus-studio (inspect, export, dry-run)."""
from __future__ import annotations

import json
from pathlib import Path

from stimulus_studio import cli
from tests.conftest import build_synthetic_glb


def test_cli_inspect_and_export(tmp_path: Path, capsys):
    src = build_synthetic_glb(tmp_path / 'C1.glb')
    assert cli.main(['inspect', str(src)]) == 0
    inv = json.loads(capsys.readouterr().out)
    assert inv['missing_landmarks'] == []
    assert 'Walk_Cycle' in inv['clips']
    assert len(inv['sha256']) == 64

    settings_path = tmp_path / 'settings.json'
    settings_path.write_text(
        json.dumps({'clip': 'Walk_Cycle', 'materials': {'0': {'rgb': [0.2, 0.4, 0.6]}}}),
        encoding='utf-8',
    )
    dst = tmp_path / 'C1_modified.glb'
    assert cli.main(['export', str(src), str(dst), '--settings', str(settings_path)]) == 0
    rec = json.loads(capsys.readouterr().out)
    assert dst.is_file()
    assert rec['clip'] == 'Walk_Cycle'
    assert rec['baked_materials'] == ['0']


def test_cli_dry_run_without_assets(tmp_path: Path, capsys):
    out = tmp_path / 'study_dry_run'
    assert cli.main(['dry-run', '--output', str(out), '--seed', '42']) == 0
    summary = json.loads(capsys.readouterr().out)
    assert summary['conditions'] == 8
    assert summary['trials'] == 8
    assert summary['matched_pairs'] == 12
    assert summary['timing_basis'] == 'planned'
    assert summary['missing_assets'] == 6
    assert (out / 'recipe.json').is_file()
    assert (out / 'trials.csv').is_file()
    assert (out / 'planned_events.tsv').is_file()
