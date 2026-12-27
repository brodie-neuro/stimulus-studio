# Copyright 2026 Stimulus Studio contributors.
# Licensed under the Apache License, Version 2.0.
"""Automated tests for selective release fetching, multi-trial batch orchestration,
measured_events.tsv validation, upgraded portable Studio UI endpoints, and citation metadata.
"""
from __future__ import annotations

import csv
import hashlib
import json
import sys
import threading
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

import pytest

from stimulus_studio import batch, cli, demo_motion, environments, experiment, fetch

REPO_ROOT = Path(__file__).resolve().parents[1]

# Minimal valid 1x1 PNG bytes for preview serving tests
_PNG_1X1 = (
    b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01'
    b'\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8\xcf\xc0'
    b'\x00\x00\x03\x01\x01\x00\x18\xdd\x8d\xb0\x00\x00\x00\x00IEND\xaeB`\x82'
)


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _build_synthetic_char_zip(out_dir: Path, char_id: str, zip_name: str) -> Path:
    glb_bytes = demo_motion.fixture()
    char_json = json.dumps({'schema_version': 1, 'character_id': char_id, 'glb_file': f'{char_id}.glb'}).encode('utf-8')
    entries = {
        f'{char_id}/{char_id}.glb': glb_bytes,
        f'{char_id}/character.json': char_json,
    }
    csum_lines = [f'{_sha256_bytes(v)}  {k[len(char_id) + 1:]}' for k, v in sorted(entries.items())]
    entries[f'{char_id}/checksums.sha256'] = ('\n'.join(csum_lines) + '\n').encode('utf-8')
    zp = out_dir / zip_name
    with zipfile.ZipFile(zp, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
        for k, v in entries.items():
            zf.writestr(k, v)
    zsha = _sha256_bytes(zp.read_bytes())
    (out_dir / f'{zip_name}.sha256').write_text(f'{zsha}  {zip_name}\n', encoding='utf-8')
    return zp


# ---------------------------------------------------------------------------
# 1. Selective Release Fetcher (Offline Mirror + Verification + Dry-Run)
# ---------------------------------------------------------------------------


def test_fetch_catalog_and_dry_run(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    items = fetch.list_fetchable_assets()
    assert len(items) == 22  # 19 environments + 3 cleared characters
    assert fetch.resolve_release_asset('E01')['asset_id'] == 'R01'
    assert fetch.resolve_release_asset('E18')['asset_id'] == 'H03'
    assert fetch.resolve_release_asset('E19')['release_tag'] == 'v0.7.0'
    assert fetch.resolve_release_asset('ML1')['release_tag'] == 'v0.5.0'

    dry = fetch.fetch_assets(['E01', 'C1', 'ML1'], tmp_path / 'assets', dry_run=True)
    assert dry['ok'] is True
    assert dry['dry_run'] is True
    assert len(dry['items']) == 3
    assert dry['total_download_mb'] == round(90.51 + 13.69 + 5.07, 2)

    rc = cli.main(['fetch', '--list', '--kind', 'character'])
    assert rc == 0
    listed = json.loads(capsys.readouterr().out)
    assert [a['asset_id'] for a in listed['assets']] == ['C1', 'ML1', 'ML2']


def test_fetch_offline_install_and_tamper_rejection(tmp_path: Path) -> None:
    src_mirror = tmp_path / 'mirror'
    src_mirror.mkdir()

    # Build a valid synthetic packaged environment R01 archive in mirror
    raw_blend = tmp_path / 'src.blend'
    raw_blend.write_bytes(b'BLENDER-v405synthetic')
    prev = tmp_path / 'overview.png'
    prev.write_bytes(_PNG_1X1)
    pkg_res = environments.package_environment(
        'R01',
        source_blend=raw_blend,
        output_dir=tmp_path / 'pkg_stage',
        previews={'overview.png': prev},
        create_zip=True,
        overwrite=True,
    )
    r01_zip = src_mirror / 'stimulus-studio-env-R01-v0.4.0.zip'
    r01_zip.write_bytes(Path(pkg_res['zip_path']).read_bytes())
    r01_sha = _sha256_bytes(r01_zip.read_bytes())
    (src_mirror / f'{r01_zip.name}.sha256').write_text(f'{r01_sha}  {r01_zip.name}\n', encoding='utf-8')

    # Build a valid synthetic character ML1 archive in mirror
    _build_synthetic_char_zip(src_mirror, 'ML1', 'stimulus-studio-char-ML1-v0.5.0.zip')

    dest = tmp_path / 'study assets with spaces'
    res = fetch.fetch_assets(
        ['E01', 'ML1'],
        dest,
        source_dir=src_mirror,
        verify=True,
        verify_pinned_sha=False,  # synthetic test zips use sidecar SHA verification
    )
    assert res['ok'] is True
    assert res['count'] == 2
    assert (dest / 'environments' / 'R01' / 'environment.blend').is_file()
    assert (dest / 'characters' / 'ML1' / 'ML1.glb').is_file()

    # Installed asset inspector detects both cleanly
    status = fetch.inspect_installed_assets(dest)
    assert status['environments_installed'] == 1
    assert status['characters_installed'] == 1
    r01_stat = next(e for e in status['environments'] if e['canonical_id'] == 'E01')
    assert r01_stat['installed'] is True
    assert r01_stat['previews'] == ['overview.png']

    # Tampered sidecar SHA must fail cleanly
    (src_mirror / f'{r01_zip.name}.sha256').write_text('0' * 64 + f'  {r01_zip.name}\n', encoding='utf-8')
    with pytest.raises(ValueError, match='SHA-256 sidecar mismatch'):
        fetch.fetch_assets(['E01'], tmp_path / 'dest2', source_dir=src_mirror, verify_pinned_sha=False)


# ---------------------------------------------------------------------------
# 2. Multi-Trial Batch Orchestrator, Resume, & Measured Timing Logs
# ---------------------------------------------------------------------------


def test_batch_plan_stage_dry_run_and_measured_events(tmp_path: Path) -> None:
    spec = experiment.default_recipe_spec(
        actors=('C1', 'ML1'),
        environments=('E01', 'E04'),
        props=('apple', 'orange'),
        fps=24,
        seed=42,
    )
    batch_dir = tmp_path / 'batch run'
    planned = batch.plan_batch(spec, batch_dir, profile='production', engine='CYCLES', strict_fps=True)
    assert planned['ok'] is True
    assert planned['manifest']['local_render_enabled'] is False
    assert planned['manifest']['trial_count'] == 8
    assert planned['manifest']['render_profile']['resolution'] == [3840, 2160]
    assert (batch_dir / 'batch_manifest.json').is_file()
    assert (batch_dir / 'render_batch.sh').is_file()
    assert (batch_dir / 'render_batch.ps1').is_file()
    assert '--render-anim' in planned['render_batch_sh']

    manifest_path = batch_dir / 'batch_manifest.json'
    st = batch.batch_status(manifest_path)
    assert st['total'] == 8
    assert st['counts']['planned'] == 8

    # Stage dry-run never launches Blender or renders
    stg = batch.stage_batch(manifest_path, assets_root=tmp_path / 'assets', dry_run=True)
    assert stg['ok'] is True
    assert stg['local_render_enabled'] is False
    assert len(stg['planned_commands']) == 8

    # Resume logic skips an already-staged trial whose SHA-256 matches
    mdata = json.loads(manifest_path.read_text(encoding='utf-8'))
    t0 = mdata['trials'][0]
    fake_blend = batch_dir / t0['staged_blend_rel']
    fake_blend.parent.mkdir(parents=True, exist_ok=True)
    fake_blend.write_bytes(b'BLENDER-staged-trial-0')
    t0['status'] = 'staged'
    t0['staged_blend_sha256'] = _sha256_bytes(fake_blend.read_bytes())
    manifest_path.write_text(json.dumps(mdata, indent=2) + '\n', encoding='utf-8')

    stg_resume = batch.stage_batch(manifest_path, assets_root=tmp_path / 'assets', resume=True, dry_run=True)
    assert stg_resume['skipped_resumed'] == [t0['trial_id']]
    assert len(stg_resume['planned_commands']) == 7

    # Post-render measured_events.tsv validation keeps planned vs measured strictly separate
    measured_in = [
        {
            'trial_id': t0['trial_id'],
            'event_type': 'onset',
            'measured_frame_zero_based': 0,
            'measured_time_s': 0.002,
            'measurement_source': 'photometer_log',
        },
        {
            'trial_id': t0['trial_id'],
            'event_type': 'first_contact',
            'measured_frame_zero_based': 48,
            'measurement_source': 'rendered_frame_probe',
        },
    ]
    out_tsv = batch_dir / 'measured_events.tsv'
    msum = batch.record_measured_events(
        manifest_path,
        measured_in,
        out_tsv,
        summary_json=batch_dir / 'measured_summary.json',
        max_abs_delta_ms=10.0,
    )
    assert msum['ok'] is True
    assert msum['timing_basis'] == 'measured'
    assert msum['events_recorded'] == 2
    assert msum['max_abs_delta_ms_observed'] == 2.0

    with out_tsv.open('r', encoding='utf-8') as fh:
        rows = list(csv.DictReader(fh, delimiter='\t'))
    assert len(rows) == 2
    assert all(r['timing_basis'] == 'measured' for r in rows)
    assert rows[0]['delta_ms'] == '2.0'

    # Missing measurement_source must be rejected
    with pytest.raises(ValueError, match='measurement_source'):
        batch.record_measured_events(
            manifest_path,
            [{'trial_id': t0['trial_id'], 'event_type': 'onset', 'measured_frame_zero_based': 0}],
            batch_dir / 'bad.tsv',
        )


# ---------------------------------------------------------------------------
# 3. Upgraded Portable Studio UI (Previews, Asset Status, Condition Diff, Batch Plan)
# ---------------------------------------------------------------------------


def test_studio_v06_endpoints_previews_diff_and_batch(tmp_path: Path) -> None:
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))
    from studio.server import create_studio_server

    # Stage a mock installed R01 environment with a valid preview PNG
    env_dir = tmp_path / 'environments' / 'R01'
    (env_dir / 'previews').mkdir(parents=True)
    (env_dir / 'environment.json').write_text(json.dumps({'env_id': 'R01', 'native_fps': 24}), encoding='utf-8')
    (env_dir / 'environment.blend').write_bytes(b'BLENDER-mock')
    (env_dir / 'previews' / 'overview.png').write_bytes(_PNG_1X1)

    httpd = create_studio_server(host='127.0.0.1', port=0, assets_root=tmp_path)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    base = f'http://127.0.0.1:{port}'
    try:
        # Asset status reports E01 installed with preview URL
        with urllib.request.urlopen(f'{base}/api/assets/status') as resp:
            st = json.loads(resp.read().decode('utf-8'))
            assert st['environments_installed'] == 1
            e01 = next(e for e in st['environments'] if e['canonical_id'] == 'E01')
            assert e01['preview_urls'] == ['/api/previews/E01/overview.png']

        # Preview PNG served cleanly
        with urllib.request.urlopen(f'{base}/api/previews/E01/overview.png') as resp:
            assert resp.status == 200
            assert resp.headers.get_content_type() == 'image/png'
            assert resp.read() == _PNG_1X1

        # Non-PNG / traversal preview request rejected with 403
        with pytest.raises(urllib.error.HTTPError) as exc_bad:
            urllib.request.urlopen(f'{base}/api/previews/E01/environment.json')
        assert exc_bad.value.code == 403

        # Side-by-side variable-isolation diff endpoint
        diff_payload = {
            'condition_a': {
                'environment': 'E04', 'fps': 24,
                'lighting': {'preset': 'standard', 'temperature_k': 5500},
                'props': [{'id': 'p1', 'asset': 'apple', 'anchor': 'PROP_ANCHOR_01'}],
            },
            'condition_b': {
                'environment': 'E04', 'fps': 24,
                'lighting': {'preset': 'standard', 'temperature_k': 5500},
                'props': [{'id': 'p1', 'asset': 'orange', 'anchor': 'PROP_ANCHOR_01'}],
            },
            'expected_changed': ['props'],
        }
        req_diff = urllib.request.Request(
            f'{base}/api/environments/diff-conditions',
            data=json.dumps(diff_payload).encode('utf-8'),
            headers={'Content-Type': 'application/json', 'Origin': base},
            method='POST',
        )
        with urllib.request.urlopen(req_diff) as resp:
            dres = json.loads(resp.read().decode('utf-8'))
            assert dres['ok'] is True
            assert dres['isolation']['ok'] is True
            assert dres['isolation']['changed_keys'] == ['props']
            assert 'lighting' in dres['isolation']['unchanged_keys']

        # Remote batch plan endpoint (never renders locally)
        req_batch = urllib.request.Request(
            f'{base}/api/batch/plan',
            data=json.dumps({
                'actors': ['C1', 'ML1'], 'environments': ['E01', 'E04'],
                'props': ['apple', 'orange'], 'fps': 24, 'profile': 'preview',
            }).encode('utf-8'),
            headers={'Content-Type': 'application/json', 'Origin': base},
            method='POST',
        )
        with urllib.request.urlopen(req_batch) as resp:
            bres = json.loads(resp.read().decode('utf-8'))
            assert bres['ok'] is True
            assert bres['manifest']['local_render_enabled'] is False
            assert bres['manifest']['trial_count'] == 8
            assert '1440' in bres['render_batch_sh']
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=3.0)


# ---------------------------------------------------------------------------
# 4. Citation Authorship, ORCID & Institutional Affiliation Metadata
# ---------------------------------------------------------------------------


def test_citation_orcid_and_affiliation() -> None:
    cff = (REPO_ROOT / 'CITATION.cff').read_text(encoding='utf-8')
    assert 'given-names: "Brodie"' in cff
    assert 'family-names: "Mangan"' in cff
    assert '0009-0002-8466-5423' in cff
    assert 'Memory Lab, Hebrew University of Jerusalem' in cff
