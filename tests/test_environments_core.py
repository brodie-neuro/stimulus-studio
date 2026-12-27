# Copyright 2026 Stimulus Studio contributors.
# Licensed under the Apache License, Version 2.0.
"""Pure-Python unit tests for stimulus_studio.environments (v0.2.0 core)."""
from __future__ import annotations

import json
from pathlib import Path
import zipfile

import pytest

from stimulus_studio import cli, environments, experiment


def _make_synthetic_asset_root(base: Path) -> tuple[Path, list[str]]:
    assets = base / 'CC0 Asset Library With Spaces'
    deps = [
        'textures/oak_planks/oak_planks_Diffuse.jpg',
        'hdris/studio_sky_2k.exr',
        'models/planter_01/textures/planter_diff.png',
    ]
    for idx, rel in enumerate(deps):
        p = assets / Path(*rel.split('/'))
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(f'synthetic-cc0-asset-{idx}'.encode('utf-8'))
    return assets, deps


def _make_synthetic_blend(base: Path, name: str = 'scene.blend') -> Path:
    p = base / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(b'BLENDER-v405_SYNTHETIC_FIXTURE_ONLY')
    return p


def test_registry_lists_17_canonical_environments_and_rejects_duplicates(tmp_path: Path) -> None:
    reg = environments.default_registry()
    all_envs = reg.list_environments()
    assert len(all_envs) == 19
    assert len(reg.list_environments(suite='expanded_8')) == 8
    assert len(reg.list_environments(suite='episodic_vehicles')) == 2
    assert len(reg.list_environments(suite='original_5')) == 5
    assert len(reg.list_environments(suite='lifts_4')) == 4
    assert reg.get('H01')['native_fps'] == 24

    with pytest.raises(ValueError, match='Invalid environment identifier'):
        reg.get('../escape')
    with pytest.raises(KeyError, match='Unknown environment identifier'):
        reg.get('DOES_NOT_EXIST')
    with pytest.raises(ValueError, match='Duplicate environment identifier'):
        reg.register({'env_id': 'H01', 'title': 'Duplicate'})

    # BYOE custom registry extension
    custom_file = tmp_path / 'custom_envs.json'
    custom_file.write_text(
        json.dumps({'environments': [{'env_id': 'CUSTOM_LAB_01', 'title': 'Custom Lab', 'native_fps': 30}]}),
        encoding='utf-8',
    )
    added = reg.load_custom_file(custom_file)
    assert added == ['CUSTOM_LAB_01']
    assert reg.get('CUSTOM_LAB_01')['native_fps'] == 30


def test_portable_path_normalization_rejects_drive_letters_and_personal_paths() -> None:
    assert environments.normalize_rel_posix('textures\\wood floor\\oak_diff.jpg') == 'textures/wood floor/oak_diff.jpg'
    assert environments.normalize_rel_posix('//assets/hdris/sky_2k.exr') == 'assets/hdris/sky_2k.exr'

    for bad in (
        r'C:\Users\researcher\scene.blend',
        '/etc/passwd',
        '../outside/secret.png',
        'textures/../../AppData/Local/Temp/tmp123/art.png',
        'Users/alice/textures/a.png',
    ):
        with pytest.raises(ValueError):
            environments.normalize_rel_posix(bad)


def test_standalone_package_install_and_validate_with_spaces_in_paths(tmp_path: Path) -> None:
    asset_root, deps = _make_synthetic_asset_root(tmp_path)
    src_blend = _make_synthetic_blend(tmp_path / 'Build Dir With Spaces', 'H01_Artisan_Coffee_Shop.blend')
    preview = tmp_path / 'overview.png'
    preview.write_bytes(b'\x89PNG\r\n\x1a\nSYNTHETIC')

    build_out = tmp_path / 'Packages Output Dir'
    pkg_res = environments.package_environment(
        'H01',
        source_blend=src_blend,
        output_dir=build_out,
        asset_root=asset_root,
        dependencies=deps,
        previews={'overview.png': preview},
        metadata_extra={
            'markers': [{'id': 'ACTOR_SPAWN_01', 'location_m': [0.0, 0.0, 0.0]}],
            'cameras': [{'id': 'CAMERA_STANDARD'}],
            'props': [{'semantic_id': 'PROP_H01_MUG_01'}],
        },
        create_zip=True,
    )
    assert pkg_res['ok'] is True
    assert pkg_res['zip_path'] is not None
    assert Path(pkg_res['zip_path']).is_file()

    # Install into a completely separate directory containing spaces (clean-machine simulation)
    install_dest = tmp_path / 'Clean Machine Labs' / 'Installed Environments'
    inst = environments.install_environment(pkg_res['zip_path'], install_dest)
    assert inst['ok'] is True
    assert inst['env_id'] == 'H01'
    assert inst['validation']['ok'] is True
    assert inst['validation']['dependency_sources']['package'] == 3

    # Verify validate_all passes
    all_rep = environments.validate_all_packages(install_dest)
    assert all_rep['ok'] is True
    assert all_rep['passed'] == 1

    # Tampering with a packaged texture must fail SHA-256 checksum validation
    installed_tex = Path(inst['installed_dir']) / 'assets' / 'textures' / 'oak_planks' / 'oak_planks_Diffuse.jpg'
    installed_tex.write_bytes(b'CORRUPTED_BYTES')
    bad_rep = environments.validate_environment_package(inst['installed_dir'])
    assert bad_rep['ok'] is False
    assert bad_rep['checks']['checksums_verified'] is False


def test_shared_asset_library_mode_and_missing_dependency_diagnostics(tmp_path: Path) -> None:
    asset_root, deps = _make_synthetic_asset_root(tmp_path)
    src_blend = _make_synthetic_blend(tmp_path)

    out_dir = tmp_path / 'shared_pkgs'
    pkg_res = environments.package_environment(
        'R01',
        source_blend=src_blend,
        output_dir=out_dir,
        asset_root=asset_root,
        dependencies=deps,
        shared_library_mode=True,
    )
    pkg_dir = Path(pkg_res['package_dir'])
    assert pkg_res['package_mode'] == 'shared_library'
    # Assets were NOT duplicated into pkg_dir/assets
    assert not any((pkg_dir / 'assets').rglob('*'))

    # Without --shared-assets, validation explicitly flags missing dependencies
    fail_rep = environments.validate_environment_package(pkg_dir)
    assert fail_rep['ok'] is False
    assert fail_rep['missing_dependency_count'] == 3

    # With shared_assets_root, validation passes cleanly
    ok_rep = environments.validate_environment_package(pkg_dir, shared_assets_root=asset_root)
    assert ok_rep['ok'] is True
    assert ok_rep['dependency_sources']['shared_assets'] == 3


def test_validation_catches_duplicate_env_ids_duplicate_semantic_ids_and_characters(tmp_path: Path) -> None:
    src_blend = _make_synthetic_blend(tmp_path)
    pkgs = tmp_path / 'envs'
    environments.package_environment('H02', source_blend=src_blend, output_dir=pkgs)
    # Create a second folder claiming the exact same env_id 'H02'
    dup_dir = pkgs / 'H02_copy'
    dup_dir.mkdir()
    for p in (pkgs / 'H02').iterdir():
        if p.is_file():
            (dup_dir / p.name).write_bytes(p.read_bytes())
        elif p.is_dir():
            (dup_dir / p.name).mkdir()
            for sub in p.iterdir():
                if sub.is_file():
                    (dup_dir / p.name / sub.name).write_bytes(sub.read_bytes())
    rep_all = environments.validate_all_packages(pkgs)
    assert rep_all['ok'] is False
    assert 'H02' in rep_all['duplicate_env_ids']

    # Duplicate semantic object IDs & character contamination fail validation
    bad_dir = tmp_path / 'bad_env'
    environments.package_environment('K01', source_blend=src_blend, output_dir=bad_dir)
    k01 = bad_dir / 'K01'
    meta = json.loads((k01 / 'environment.json').read_text(encoding='utf-8'))
    meta['markers'] = [{'id': 'DUP_ID'}, {'id': 'DUP_ID'}]
    meta['armature_count'] = 1
    meta['contains_characters'] = True
    (k01 / 'environment.json').write_text(json.dumps(meta), encoding='utf-8')
    rep_bad = environments.validate_environment_package(k01, verify_hashes=False)
    assert rep_bad['ok'] is False
    assert rep_bad['checks']['unique_semantic_ids'] is False
    assert rep_bad['checks']['character_free'] is False


def test_asset_manifest_validation_enforces_third_party_license_separation() -> None:
    good = {
        'schema_version': 1,
        'software_license': 'Apache-2.0',
        'assets': [
            {
                'asset_id': 'polyhaven:texture:wood_floor',
                'category': 'texture',
                'origin': 'third_party',
                'provider': 'Poly Haven',
                'license': 'CC0-1.0',
                'license_url': 'https://creativecommons.org/publicdomain/zero/1.0/',
                'source_url': 'https://polyhaven.com/a/wood_floor',
                'authors': ['Poly Haven'],
                'used_by_environments': ['H01'],
                'files': [{'relative_path': 'textures/wood_floor/diff.jpg', 'size_bytes': 123, 'sha256': 'a' * 64}],
            }
        ],
    }
    assert environments.validate_asset_manifest(good)['ok'] is True
    csv_text = environments.render_asset_manifest_csv(good)
    assert 'polyhaven:texture:wood_floor' in csv_text
    assert 'CC0-1.0' in csv_text

    # Relicensing third-party CC0 asset as Apache-2.0 must be rejected!
    relicensed = json.loads(json.dumps(good))
    relicensed['assets'][0]['license'] = 'Apache-2.0'
    bad_rep = environments.validate_asset_manifest(relicensed)
    assert bad_rep['ok'] is False
    assert any('Apache-2.0' in e for e in bad_rep['errors'])

    # Verify the repository's real generated ASSET_MANIFEST.json passes validation too
    repo_manifest = Path(__file__).resolve().parents[1] / 'ASSET_MANIFEST.json'
    if repo_manifest.is_file():
        loaded = environments.load_asset_manifest(repo_manifest)
        assert loaded['summary']['third_party_cc0_sets'] >= 90


def test_fps_consistency_prevents_silent_timing_mismatch() -> None:
    # 30 FPS recipe against native 24 FPS environment H01 fails under strict policy
    with pytest.raises(ValueError, match='Frame-rate mismatch'):
        experiment.default_recipe_spec(environments=('H01', 'H02'), fps=30)

    # Matching 24 FPS works and scales default planned events cleanly (never calls them measured)
    spec_24 = experiment.default_recipe_spec(environments=('H01', 'H02'), fps=24, duration_s=4.0)
    assert spec_24['fixed']['fps'] == 24
    assert spec_24['fixed']['total_frames'] == 96
    assert spec_24['fps_validation']['departures'] == []
    res_24 = experiment.run_dry_run(spec_24)
    assert res_24['recipe']['timing_basis'] == 'planned'

    # Explicit override succeeds ONLY by recording the departure explicitly
    spec_ov = experiment.default_recipe_spec(
        environments=('H01', 'H02'),
        fps=30,
        fps_policy='explicit_override',
    )
    assert len(spec_ov['fps_validation']['departures']) == 2


def test_zip_slip_archive_is_blocked_on_install(tmp_path: Path) -> None:
    evil_zip = tmp_path / 'evil.zip'
    with zipfile.ZipFile(evil_zip, 'w') as zf:
        zf.writestr('../escape.txt', 'pwned')
    with pytest.raises(ValueError, match='traverse upward'):
        environments.install_environment(evil_zip, tmp_path / 'dest')


def test_cli_environments_commands(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(['environments', 'list', '--suite', 'expanded_8']) == 0
    listed = json.loads(capsys.readouterr().out)
    assert listed['count'] == 8

    assert cli.main(['environments', 'inspect', 'H01']) == 0
    insp = json.loads(capsys.readouterr().out)
    assert insp['environment']['env_id'] == 'H01'

    asset_root, deps = _make_synthetic_asset_root(tmp_path)
    src_blend = _make_synthetic_blend(tmp_path)
    deps_json = tmp_path / 'deps.json'
    deps_json.write_text(json.dumps(deps), encoding='utf-8')
    pkgs = tmp_path / 'pkgs'

    assert cli.main([
        'environments', 'package', 'R02',
        '--source-blend', str(src_blend),
        '--output', str(pkgs),
        '--asset-root', str(asset_root),
        '--dependencies-json', str(deps_json),
        '--archive',
    ]) == 0
    pkg_out = json.loads(capsys.readouterr().out)
    assert pkg_out['ok'] is True

    inst_dir = tmp_path / 'installed'
    assert cli.main(['environments', 'install', pkg_out['zip_path'], '--dest', str(inst_dir)]) == 0
    inst_out = json.loads(capsys.readouterr().out)
    assert inst_out['ok'] is True

    assert cli.main(['environments', 'validate', 'R02', '--env-root', str(inst_dir), '--recipe-fps', '24']) == 0
    val_out = json.loads(capsys.readouterr().out)
    assert val_out['ok'] is True

    # FPS mismatch returns non-zero exit code under strict validation
    assert cli.main(['environments', 'validate', 'R02', '--env-root', str(inst_dir), '--recipe-fps', '30']) == 1
    bad_val = json.loads(capsys.readouterr().out)
    assert bad_val['ok'] is False

    assert cli.main(['environments', 'validate-all', '--env-root', str(inst_dir)]) == 0
    vall_out = json.loads(capsys.readouterr().out)
    assert vall_out['ok'] is True
