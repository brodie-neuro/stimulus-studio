# Copyright 2026 Stimulus Studio contributors.
# Licensed under the Apache License, Version 2.0.
"""Automated tests for repository consolidation, anonymisation, neutral catalogs,
JSON schemas, portable Studio HTTP server, self-contained example, and path hygiene.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import threading
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from stimulus_studio import anonymize, characters, cli, demo_motion, environments, experiment, portable

REPO_ROOT = Path(__file__).resolve().parents[1]


# ---------------------------------------------------------------------------
# 1. GLB Anonymisation & Binary BIN Invariance
# ---------------------------------------------------------------------------


def test_anonymize_glb_preserves_bin_and_bones(tmp_path: Path) -> None:
    src = tmp_path / 'raw_actor.glb'
    src.write_bytes(demo_motion.fixture())
    doc, blob = portable.load_glb(src)
    doc['scenes'][0]['name'] = 'SubjectAlpha_MainScene'
    doc['skins'][0]['name'] = 'SubjectAlpha_Skin'
    if doc.get('materials'):
        doc['materials'][0]['name'] = 'SubjectAlpha_Mat'
    named = tmp_path / 'named.glb'
    portable.save_glb(named, doc, blob)

    out = tmp_path / 'C1.glb'
    res = anonymize.anonymize_glb(
        named,
        out,
        neutral_id='C1',
        redact_tokens=['SubjectAlpha'],
    )
    assert res['ok'] is True
    assert res['character_id'] == 'C1'
    assert res['bin_buffer_unchanged'] is True
    assert res['remaining_blocked_tokens'] == 0
    assert res['renamed_entries'] >= 2

    out_doc, _ = portable.load_glb(out)
    assert anonymize.scan_glb_for_tokens(out_doc, ['SubjectAlpha']) == []
    assert out_doc['asset']['extras']['stimulus_studio_character_id'] == 'C1'
    assert out_doc['asset']['extras']['stimulus_studio_anonymized'] is True

    # Overwrite protection
    with pytest.raises(FileExistsError):
        anonymize.anonymize_glb(named, out, neutral_id='C1', redact_tokens=['SubjectAlpha'])


def test_anonymize_rejects_invalid_neutral_ids(tmp_path: Path) -> None:
    src = tmp_path / 'a.glb'
    src.write_bytes(demo_motion.fixture())
    for bad_id in ('person1', 'C0', 'ML0', 'operator_07', '../C1', ''):
        with pytest.raises(ValueError):
            anonymize.anonymize_glb(src, tmp_path / 'out.glb', neutral_id=bad_id, redact_tokens=['foo'])


# ---------------------------------------------------------------------------
# 2. Neutral Character Catalog & 22-Clip Inventory Scope
# ---------------------------------------------------------------------------


def test_character_catalog_and_accessory_metadata() -> None:
    all_chars = characters.list_characters()
    pub_chars = characters.list_characters(public_only=True)
    assert [c['character_id'] for c in pub_chars] == ['C1', 'ML1', 'ML2']
    assert len(all_chars) == 8

    c1 = characters.get_character('C1')
    assert c1['mapped_skeletal_joints'] == 88
    assert c1['accessory_controls'] == 4
    assert c1['total_skin_joints'] == 92
    assert 'accessory' in c1['accessory_notes'].lower()

    ml1 = characters.get_character('ML1')
    ml2 = characters.get_character('ML2')
    assert ml1['kind'] == 'robot' and ml2['kind'] == 'robot'
    assert ml1['mapped_skeletal_joints'] == 88 and ml2['mapped_skeletal_joints'] == 88

    clips = characters.clip_inventory()
    assert clips['count'] == 22
    assert len(clips['clips']) == 22
    assert 'not claimed' in clips['scope_note'].lower()

    with pytest.raises(KeyError):
        characters.get_character('UNKNOWN_99')


# ---------------------------------------------------------------------------
# 3. Canonical E01-E19 <-> R01-L04, H03-H04 Environment Aliasing
# ---------------------------------------------------------------------------


def test_canonical_e01_to_e19_aliases_consistent() -> None:
    reg = environments.default_registry()
    items = reg.list_environments()
    assert len(items) == 19

    canonical_ids = {item['canonical_id'] for item in items}
    assert canonical_ids == {f'E{i:02d}' for i in range(1, 20)}

    # E04 <-> H01, E06 <-> K01, E18 <-> H03, E19 <-> H04 resolve identically across modules
    assert reg.get('E04')['env_id'] == 'H01'
    assert reg.get('E06')['env_id'] == 'K01'
    assert reg.get('E18')['env_id'] == 'H03'
    assert reg.get('E19')['env_id'] == 'H04'
    assert len(reg.list_environments(suite='episodic_vehicles')) == 2
    assert len(environments.get_environment_props('E18')) == 5
    assert len(environments.get_environment_props('E19')) == 5
    # Verify hinge_x constraint math (vehicle boot/bonnet)
    boot_prop = next(p for p in environments.get_environment_props('E18') if p['category'] == 'vehicle_boot')
    boot_open = environments.compute_constraint_offset(boot_prop['interaction'], 1.0)
    assert boot_open['rotation_x_deg'] == 75.0
    assert boot_open['rotation_z_deg'] == 0.0
    assert environments.get_staging_spec('E06')['ACTOR_SPAWN_01'] == [0.0, -0.45, 0.013]
    assert len(environments.build_standard_marker_records('E06')) == len(environments.build_standard_marker_records('K01'))
    assert len(environments.get_environment_props('E04')) == len(environments.get_environment_props('H01'))

    # Condition resolution accepts E04 cleanly and enforces native 24 FPS
    resolved = environments.resolve_condition(
        {'environment': 'E04', 'fps': 24, 'props': [{'id': 'p1', 'asset': 'orange', 'anchor': 'PROP_ANCHOR_01'}]},
        strict_fps=True,
    )
    assert resolved['environment'] == 'E04'
    assert resolved['departures'] == []

    # Experiment recipe enforces strict 24 FPS when using E04/E05
    with pytest.raises(ValueError, match='Frame-rate mismatch'):
        experiment.default_recipe_spec(actors=('C1', 'ML1'), environments=('E04', 'E05'), fps=30, fps_policy='strict')
    spec_24 = experiment.default_recipe_spec(actors=('C1', 'ML1'), environments=('E04', 'E05'), fps=24, fps_policy='strict')
    assert spec_24['fixed']['fps'] == 24


# ---------------------------------------------------------------------------
# 4. Schemas, Manifests & Required Public Deliverables
# ---------------------------------------------------------------------------


def test_required_deliverables_and_manifests_exist() -> None:
    required_docs = [
        'README.md',
        'LICENSE',
        'NOTICE',
        'THIRD_PARTY_NOTICES.md',
        'PROVENANCE.md',
        'CITATION.cff',
        'REPOSITORY_CONSOLIDATION.md',
        'ARCHITECTURE.md',
        'ASSET_DISTRIBUTION.md',
        'ASSET_LICENSES.md',
        'INSTALLATION.md',
        'RESEARCHER_QUICKSTART.md',
        'BYOC.md',
        'BYOE.md',
        'VALIDATION.md',
        'PUBLICATION_READINESS.md',
    ]
    for name in required_docs:
        p = REPO_ROOT / name
        assert p.is_file() and p.stat().st_size > 100, f'Missing or empty deliverable: {name}'

    # All 5 JSON schemas parse cleanly
    schema_files = [
        'asset_manifest.schema.json',
        'character_manifest.schema.json',
        'condition.schema.json',
        'environment.schema.json',
        'experiment_recipe.schema.json',
    ]
    for sf in schema_files:
        data = json.loads((REPO_ROOT / 'schemas' / sf).read_text(encoding='utf-8'))
        assert data.get('$schema', '').startswith('https://json-schema.org/')
        assert data.get('type') == 'object'

    # Manifests satisfy structural contracts
    char_manifest = json.loads((REPO_ROOT / 'characters' / 'character_manifest.json').read_text(encoding='utf-8'))
    assert char_manifest['schema_version'] == 1
    assert len(char_manifest['characters']) == 8
    assert char_manifest['clip_inventory']['count'] == 22
    for ch in char_manifest['characters']:
        assert anonymize.NEUTRAL_CHAR_ID_RE.fullmatch(ch['character_id'])

    env_manifest = json.loads((REPO_ROOT / 'environments' / 'environment_manifest.json').read_text(encoding='utf-8'))
    assert env_manifest['count'] == 19
    assert len(env_manifest['environments']) == 19
    assert all(e['armature_count'] == 0 and e['third_party_license'] != 'Apache-2.0' for e in env_manifest['environments'])

    clips_manifest = json.loads((REPO_ROOT / 'motions' / 'clip_inventory.json').read_text(encoding='utf-8'))
    assert clips_manifest['count'] == 22

    props_manifest = json.loads((REPO_ROOT / 'props' / 'prop_library.json').read_text(encoding='utf-8'))
    assert len(props_manifest['common_props']) == 10

    asset_manifest = json.loads((REPO_ROOT / 'ASSET_MANIFEST.json').read_text(encoding='utf-8'))
    assert asset_manifest['schema_version'] == 1
    assert asset_manifest['software_license'] == 'Apache-2.0'
    assert len(asset_manifest['assets']) >= 90


# ---------------------------------------------------------------------------
# 5. Portable Localhost Studio Server (Pure Python, Ephemeral Port)
# ---------------------------------------------------------------------------


def test_portable_studio_server_loopback_and_cors_guards() -> None:
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))
    from studio.server import create_studio_server

    with pytest.raises(ValueError, match='loopback'):
        create_studio_server(host='0.0.0.0', port=0)

    httpd = create_studio_server(host='127.0.0.1', port=0)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    base = f'http://127.0.0.1:{port}'
    try:
        with urllib.request.urlopen(f'{base}/') as resp:
            assert resp.status == 200
            assert b'Stimulus Studio' in resp.read()

        with urllib.request.urlopen(f'{base}/api/health') as resp:
            health = json.loads(resp.read().decode('utf-8'))
            assert health['ok'] is True

        with urllib.request.urlopen(f'{base}/api/environments') as resp:
            envs = json.loads(resp.read().decode('utf-8'))
            assert len(envs['environments']) == 19
            assert len(envs['common_props']) == 10

        with urllib.request.urlopen(f'{base}/api/characters?public_only=true') as resp:
            chars = json.loads(resp.read().decode('utf-8'))
            assert [c['character_id'] for c in chars['characters']] == ['C1', 'ML1', 'ML2']

        # Valid same-origin JSON POST to resolve-condition
        req = urllib.request.Request(
            f'{base}/api/environments/resolve-condition',
            data=json.dumps({'environment': 'E04', 'fps': 24}).encode('utf-8'),
            headers={'Content-Type': 'application/json', 'Origin': base},
            method='POST',
        )
        with urllib.request.urlopen(req) as resp:
            res = json.loads(resp.read().decode('utf-8'))
            assert res['ok'] is True
            assert res['resolved']['environment'] == 'E04'

        # Valid JSON POST to dry-run
        req_dry = urllib.request.Request(
            f'{base}/api/experiment/dry-run',
            data=json.dumps({'actors': ['C1', 'ML1'], 'environments': ['E01', 'E04'], 'fps': 24, 'seed': 42}).encode('utf-8'),
            headers={'Content-Type': 'application/json', 'Origin': base},
            method='POST',
        )
        with urllib.request.urlopen(req_dry) as resp:
            dry = json.loads(resp.read().decode('utf-8'))
            assert dry['ok'] is True
            assert dry['recipe']['condition_count'] == 8
            assert dry['recipe']['timing_basis'] == 'planned'

        # Cross-origin POST must be blocked with 403
        bad_req = urllib.request.Request(
            f'{base}/api/environments/resolve-condition',
            data=json.dumps({'environment': 'E04', 'fps': 24}).encode('utf-8'),
            headers={'Content-Type': 'application/json', 'Origin': 'https://evil.example'},
            method='POST',
        )
        with pytest.raises(urllib.error.HTTPError) as exc_info:
            urllib.request.urlopen(bad_req)
        assert exc_info.value.code == 403
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=3.0)


# ---------------------------------------------------------------------------
# 6. CLI New Commands & Self-Contained Example
# ---------------------------------------------------------------------------


def test_cli_characters_and_self_contained_example(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    rc = cli.main(['characters', 'list', '--public-only'])
    assert rc == 0
    out = json.loads(capsys.readouterr().out)
    assert [c['character_id'] for c in out['characters']] == ['C1', 'ML1', 'ML2']

    rc2 = cli.main(['characters', 'inspect', 'C1'])
    assert rc2 == 0
    c1 = json.loads(capsys.readouterr().out)
    assert c1['accessory_controls'] == 4

    # Run self-contained example end-to-end
    proc = subprocess.run(
        [sys.executable, str(REPO_ROOT / 'examples' / 'run_self_contained_example.py'), str(tmp_path / 'example_out')],
        check=True,
        capture_output=True,
        text=True,
    )
    summary = json.loads(proc.stdout)
    assert summary['ok'] is True
    assert summary['rig_map_ok'] is True
    assert summary['anonymized_bin_unchanged'] is True
    assert summary['variable_isolation_ok'] is True
    assert summary['timing_basis'] == 'planned'
    assert summary['factorial_conditions'] == 8


# ---------------------------------------------------------------------------
# 7. Public Repository Path Hygiene (Zero Local Windows Machine Paths)
# ---------------------------------------------------------------------------


def test_no_machine_specific_paths_in_public_repo() -> None:
    forbidden_patterns = [
        re.compile(r'[A-Za-z]:\\Users\\(?!researcher\\)', re.IGNORECASE),
        re.compile(r'Memory Lab[\\/]Blender Scene', re.IGNORECASE),
        re.compile(r'AppData\\Local\\Temp', re.IGNORECASE),
    ]
    text_suffixes = {'.py', '.md', '.json', '.csv', '.yml', '.yaml', '.toml', '.cff', '.bib', '.js', '.html', '.txt'}
    hits: list[str] = []
    for path in REPO_ROOT.rglob('*'):
        if any(part in {'.git', '__pycache__', '.pytest_cache', '.venv', 'build', 'dist'} for part in path.parts):
            continue
        if not path.is_file() or path.suffix.lower() not in text_suffixes:
            continue
        if path.resolve() == Path(__file__).resolve():
            continue
        content = path.read_text(encoding='utf-8', errors='ignore')
        for pat in forbidden_patterns:
            if pat.search(content):
                hits.append(f'{path.relative_to(REPO_ROOT)}: matched {pat.pattern}')
    assert hits == [], f'Machine-specific path leak(s) found: {hits}'
