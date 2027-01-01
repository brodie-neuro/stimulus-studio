# Copyright 2026 Stimulus Studio contributors.
# Licensed under the Apache License, Version 2.0.
"""Command-line interface for Stimulus Studio (inspect, export, dry-run, environments, map-rig, motion-qc)."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from . import __version__, anonymize, batch, characters, environments, experiment, fetch, portable


def _cmd_inspect(args: argparse.Namespace) -> int:
    doc, _ = portable.load_glb(args.glb)
    inv = portable.inspect(doc)
    inv['sha256'] = portable.digest(args.glb)
    print(json.dumps(inv, indent=2))
    return 0


def _cmd_export(args: argparse.Namespace) -> int:
    settings = json.loads(args.settings.read_text(encoding='utf-8'))
    record = portable.export(args.source, args.output, settings)
    print(json.dumps(record, indent=2))
    return 0


def _cmd_dry_run(args: argparse.Namespace) -> int:
    if args.recipe is not None:
        spec = experiment.load_recipe_spec(args.recipe)
    else:
        spec = experiment.default_recipe_spec(
            actors=[p.strip() for p in args.actors.split(',') if p.strip()],
            environments=[p.strip() for p in args.environments.split(',') if p.strip()],
            props=[p.strip() for p in args.props.split(',') if p.strip()],
            seed=args.seed,
            repeats=args.repeats,
            duration_s=args.duration,
            fps=args.fps,
            fps_policy=args.fps_policy,
        )
    result = experiment.run_dry_run(spec, asset_root=args.asset_root, inspect_glb=args.inspect_glb)
    written = experiment.write_dry_run(result, args.output, overwrite=args.overwrite)
    summary = {
        'version': __version__,
        'conditions': result['recipe']['condition_count'],
        'trials': result['recipe']['trial_count'],
        'matched_pairs': result['recipe']['matched_pair_count'],
        'timing_basis': result['recipe']['timing_basis'],
        'fps': result['recipe']['fixed']['fps'],
        'fps_departures': result['recipe']['fps_validation']['departures'],
        'missing_assets': result['recipe']['asset_report']['missing_count'],
        'ready_to_render': result['recipe']['asset_report']['ready_to_render'],
        'recipe_sha256': result['recipe']['recipe_sha256'],
        'outputs': {k: str(v) for k, v in written.items()},
    }
    print(json.dumps(summary, indent=2))
    return 0


def _cmd_env_list(args: argparse.Namespace) -> int:
    reg = environments.default_registry()
    if args.registry is not None:
        reg.load_custom_file(args.registry, allow_override=True)
    items = reg.list_environments(suite=args.suite, category=args.category)
    print(json.dumps({'count': len(items), 'environments': items}, indent=2))
    return 0


def _cmd_env_inspect(args: argparse.Namespace) -> int:
    cfg = environments.load_environment_config(args.config)
    try:
        pkg_dir = environments.resolve_environment_package_dir(args.target, env_root=args.env_root, config=cfg)
        meta = json.loads((pkg_dir / 'environment.json').read_text(encoding='utf-8'))
        payload = {'source': 'package', 'package_dir': str(pkg_dir), 'environment': meta}
    except FileNotFoundError:
        reg = environments.default_registry()
        if args.registry is not None:
            reg.load_custom_file(args.registry, allow_override=True)
        payload = {'source': 'registry', 'environment': reg.get(args.target)}
    print(json.dumps(payload, indent=2))
    return 0


def _cmd_env_validate(args: argparse.Namespace) -> int:
    cfg = environments.load_environment_config(args.config)
    pkg_dir = environments.resolve_environment_package_dir(args.target, env_root=args.env_root, config=cfg)
    shared = environments.resolve_asset_root(args.shared_assets, config=cfg, must_exist=False)
    report = environments.validate_environment_package(
        pkg_dir,
        shared_assets_root=shared,
        recipe_fps=args.recipe_fps,
        fps_policy=args.fps_policy,
        verify_hashes=not args.no_hash_check,
    )
    print(json.dumps(report, indent=2))
    return 0 if report['ok'] else 1


def _cmd_env_validate_all(args: argparse.Namespace) -> int:
    cfg = environments.load_environment_config(args.config)
    env_root = environments.resolve_environment_root(args.env_root, config=cfg)
    if env_root is None:
        raise ValueError('Supply --env-root <dir> or set STIMULUS_STUDIO_ENVIRONMENTS.')
    shared = environments.resolve_asset_root(args.shared_assets, config=cfg, must_exist=False)
    report = environments.validate_all_packages(
        env_root,
        shared_assets_root=shared,
        recipe_fps=args.recipe_fps,
        fps_policy=args.fps_policy,
        verify_hashes=not args.no_hash_check,
    )
    print(json.dumps(report, indent=2))
    return 0 if report['ok'] else 1


def _cmd_env_package(args: argparse.Namespace) -> int:
    cfg = environments.load_environment_config(args.config)
    asset_root = environments.resolve_asset_root(args.asset_root, config=cfg, must_exist=False)
    deps: list[str] = []
    if args.dependencies_json is not None:
        raw_deps = json.loads(args.dependencies_json.read_text(encoding='utf-8'))
        if isinstance(raw_deps, list):
            deps = [str(x) for x in raw_deps]
        else:
            raise ValueError('--dependencies-json must contain a JSON list of relative asset paths')
    meta_extra = json.loads(args.metadata_json.read_text(encoding='utf-8')) if args.metadata_json else None
    previews: dict[str, Path] = {}
    for p in args.preview or []:
        previews[p.name] = p

    result = environments.package_environment(
        args.env_id,
        source_blend=args.source_blend,
        output_dir=args.output,
        asset_root=asset_root,
        dependencies=deps,
        previews=previews,
        metadata_extra=meta_extra,
        shared_library_mode=args.shared_library,
        create_zip=args.archive,
        overwrite=args.overwrite,
    )
    print(json.dumps(result, indent=2))
    return 0


def _cmd_env_install(args: argparse.Namespace) -> int:
    cfg = environments.load_environment_config(args.config)
    shared = environments.resolve_asset_root(args.shared_assets, config=cfg, must_exist=False)
    result = environments.install_environment(
        args.source,
        args.dest,
        shared_assets_root=shared,
        verify=not args.no_verify,
        overwrite=args.overwrite,
    )
    print(json.dumps(result, indent=2))
    return 0


def _cmd_env_props(args: argparse.Namespace) -> int:
    payload: dict[str, object] = {'common_props': environments.list_common_props()}
    if args.env_id:
        payload['environment'] = args.env_id
        payload['environment_props'] = environments.get_environment_props(args.env_id)
    print(json.dumps(payload, indent=2))
    return 0


def _cmd_env_resolve_condition(args: argparse.Namespace) -> int:
    resolved = environments.load_and_resolve_condition(
        args.condition,
        strict_fps=args.strict_fps,
        strict_camera_conflicts=not args.allow_camera_conflicts,
    )
    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(resolved, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    print(json.dumps(resolved, indent=2))
    return 0


def _cmd_anonymize_glb(args: argparse.Namespace) -> int:
    tokens = [t.strip() for t in args.redact.split(',') if t.strip()]
    res = anonymize.anonymize_glb(
        args.source,
        args.output,
        neutral_id=args.neutral_id,
        redact_tokens=tokens,
    )
    print(json.dumps(res, indent=2))
    return 0


def _cmd_characters(args: argparse.Namespace) -> int:
    if args.char_command == 'list':
        payload = {
            'characters': characters.list_characters(public_only=args.public_only, kind=args.kind),
            'clip_inventory': characters.clip_inventory(),
        }
        print(json.dumps(payload, indent=2))
        return 0
    if args.char_command == 'inspect':
        print(json.dumps(characters.get_character(args.character_id), indent=2))
        return 0
    return 1


def _cmd_studio(args: argparse.Namespace) -> int:
    repo_root = Path(__file__).resolve().parents[2]
    if str(repo_root) not in sys.path:
        sys.path.insert(0, str(repo_root))
    from studio.server import run_studio_server
    return run_studio_server(host=args.host, port=args.port, assets_root=args.assets_root)


def _cmd_fetch(args: argparse.Namespace) -> int:
    if args.list_assets:
        items = fetch.list_fetchable_assets(kind=args.kind, base_url=args.base_url)
        print(json.dumps({'count': len(items), 'assets': items}, indent=2))
        return 0
    if not args.targets:
        raise ValueError('Provide one or more asset IDs (e.g. E01 ML1) or pass --list.')
    res = fetch.fetch_assets(
        args.targets,
        args.dest,
        base_url=args.base_url,
        source_dir=args.source_dir,
        dry_run=args.dry_run,
        verify=not args.no_verify,
        overwrite=args.overwrite,
        verify_pinned_sha=not args.skip_pinned_sha,
        shared_assets_root=args.shared_assets,
    )
    print(json.dumps(res, indent=2))
    return 0


def _cmd_batch(args: argparse.Namespace) -> int:
    if args.batch_command == 'plan':
        if args.recipe is not None:
            recipe = experiment.load_recipe_spec(args.recipe)
        else:
            recipe = experiment.default_recipe_spec(
                actors=[p.strip() for p in args.actors.split(',') if p.strip()],
                environments=[p.strip() for p in args.environments.split(',') if p.strip()],
                props=[p.strip() for p in args.props.split(',') if p.strip()],
                seed=args.seed,
                repeats=args.repeats,
                duration_s=args.duration,
                fps=args.fps,
                fps_policy=args.fps_policy,
            )
        res = batch.plan_batch(
            recipe,
            args.output,
            assets_root=args.assets_root,
            profile=args.profile,
            engine=args.engine,
            camera_preset=args.camera_preset,
            lighting_preset=args.lighting_preset,
            strict_fps=args.strict_fps,
            overwrite=args.overwrite,
        )
        summary = {
            'ok': res['ok'],
            'batch_sha256': res['manifest']['batch_sha256'],
            'trial_count': res['manifest']['trial_count'],
            'profile': res['manifest']['render_profile_name'],
            'local_render_enabled': res['manifest']['local_render_enabled'],
            'written': res['written'],
        }
        print(json.dumps(summary, indent=2))
        return 0

    if args.batch_command == 'status':
        print(json.dumps(batch.batch_status(args.manifest), indent=2))
        return 0

    if args.batch_command == 'stage':
        res = batch.stage_batch(
            args.manifest,
            assets_root=args.assets_root,
            blender_exe=args.blender,
            resume=not args.no_resume,
            dry_run=args.dry_run,
        )
        print(json.dumps(res, indent=2))
        return 0 if res['ok'] else 1

    if args.batch_command == 'record-measured':
        raw = json.loads(args.measurements.read_text(encoding='utf-8'))
        records = raw['events'] if isinstance(raw, dict) and isinstance(raw.get('events'), list) else raw
        res = batch.record_measured_events(
            args.manifest,
            records,
            args.output,
            summary_json=args.summary_json,
            max_abs_delta_ms=args.max_delta_ms,
        )
        print(json.dumps(res, indent=2))
        return 0 if res['ok'] else 1

    return 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog='stimulus-studio',
        description='Stimulus Studio: portable glTF 2.0 exports, validated Blender environments, motion QC, and factorial experiment planning.',
    )
    parser.add_argument('--version', action='version', version=f'%(prog)s {__version__}')
    sub = parser.add_subparsers(dest='command', required=True)

    p_ins = sub.add_parser('inspect', help='Inspect a self-contained GLB 2.0 file and print its structural inventory.')
    p_ins.add_argument('glb', type=Path, help='Path to a binary glTF 2.0 (.glb) file.')
    p_ins.set_defaults(func=_cmd_inspect)

    p_exp = sub.add_parser('export', help='Apply validated JSON settings to a source GLB and write a fresh portable GLB.')
    p_exp.add_argument('source', type=Path, help='Source GLB 2.0 file (read-only).')
    p_exp.add_argument('output', type=Path, help='Fresh output GLB path (refuses to overwrite existing files).')
    p_exp.add_argument('--settings', type=Path, required=True, help='JSON file with clip, transforms, hidden, materials, and optional maps.')
    p_exp.set_defaults(func=_cmd_export)

    p_anon = sub.add_parser('anonymize-glb', help='Create an anonymised copy of a self-contained GLB without modifying geometry or animations.')
    p_anon.add_argument('source', type=Path, help='Source GLB 2.0 file (read-only).')
    p_anon.add_argument('output', type=Path, help='Fresh output GLB path (refuses to overwrite existing files).')
    p_anon.add_argument('--neutral-id', type=str, required=True, help='Neutral character identifier (e.g. C1, ML1).')
    p_anon.add_argument('--redact', type=str, required=True, help='Comma-separated personal or identifying substrings to redact from glTF JSON metadata.')
    p_anon.set_defaults(func=_cmd_anonymize_glb)

    p_chars = sub.add_parser('characters', help='List or inspect neutral character catalog and embedded clip inventory.')
    char_sub = p_chars.add_subparsers(dest='char_command', required=True)
    pc_list = char_sub.add_parser('list', help='List neutral character entries (C1..C6, ML1, ML2).')
    pc_list.add_argument('--public-only', action='store_true', help='Show only public-release-eligible characters.')
    pc_list.add_argument('--kind', choices=('human', 'robot'), default=None)
    pc_list.set_defaults(func=_cmd_characters)
    pc_ins = char_sub.add_parser('inspect', help='Inspect one neutral character catalog entry.')
    pc_ins.add_argument('character_id', type=str, help='Neutral ID (e.g. C1, ML1, ML2).')
    pc_ins.set_defaults(func=_cmd_characters)

    p_studio = sub.add_parser('studio', help='Start the portable localhost researcher Studio web interface (never auto-opens external executables).')
    p_studio.add_argument('--host', type=str, default='127.0.0.1', help='Loopback bind address (default: 127.0.0.1).')
    p_studio.add_argument('--port', type=int, default=8765, help='Port number (default: 8765).')
    p_studio.add_argument('--assets-root', type=Path, default=None, help='Optional local assets root directory (environments/ and characters/).')
    p_studio.set_defaults(func=_cmd_studio)

    p_fetch = sub.add_parser('fetch', help='Download, SHA-256 verify, and install selective environment (E01-E17) or character (C1, ML1, ML2) release packs.')
    p_fetch.add_argument('targets', nargs='*', help='Asset IDs to fetch (e.g. E01 E04 C1 ML1).')
    p_fetch.add_argument('--list', dest='list_assets', action='store_true', help='List all fetchable release assets and exit.')
    p_fetch.add_argument('--kind', choices=('environment', 'character'), default=None, help='Filter --list by asset kind.')
    p_fetch.add_argument('--dest', type=Path, default=Path('./study_assets'), help='Destination root directory (default: ./study_assets).')
    p_fetch.add_argument('--base-url', type=str, default=fetch.DEFAULT_GITHUB_DOWNLOAD_BASE, help='Optional custom release base URL.')
    p_fetch.add_argument('--source-dir', type=Path, default=None, help='Optional local directory containing pre-downloaded .zip/.sha256 archives (offline mode).')
    p_fetch.add_argument('--shared-assets', type=Path, default=None, help='Optional shared CC0 asset library root.')
    p_fetch.add_argument('--dry-run', action='store_true', help='Print exact download URLs, sizes, SHA-256s, and paths without downloading.')
    p_fetch.add_argument('--no-verify', action='store_true', help='Skip SHA-256 and package verification.')
    p_fetch.add_argument('--skip-pinned-sha', action='store_true', help='Only verify companion .sha256 sidecar (for custom mirrors).')
    p_fetch.add_argument('--overwrite', action='store_true', help='Replace existing installed packages.')
    p_fetch.set_defaults(func=_cmd_fetch)

    p_batch = sub.add_parser('batch', help='Plan multi-trial scenes, generate remote GPU render scripts, stage .blends headlessly, and record measured_events.tsv.')
    batch_sub = p_batch.add_subparsers(dest='batch_command', required=True)

    pb_plan = batch_sub.add_parser('plan', help='Create batch_manifest.json, per-trial condition JSONs, and remote GPU render scripts (never renders locally).')
    pb_plan.add_argument('--recipe', type=Path, default=None, help='Optional input recipe.json file.')
    pb_plan.add_argument('--actors', type=str, default='C1,ML1', help='Comma-separated actor IDs (when --recipe is omitted).')
    pb_plan.add_argument('--environments', type=str, default='E01,E04', help='Comma-separated environment IDs.')
    pb_plan.add_argument('--props', type=str, default='apple,orange', help='Comma-separated prop IDs.')
    pb_plan.add_argument('--seed', type=int, default=experiment.DEFAULT_SEED)
    pb_plan.add_argument('--repeats', type=int, default=1)
    pb_plan.add_argument('--duration', type=float, default=experiment.DEFAULT_DURATION_S)
    pb_plan.add_argument('--fps', type=int, default=24)
    pb_plan.add_argument('--fps-policy', choices=('strict', 'explicit_override'), default='strict')
    pb_plan.add_argument('--profile', choices=('preview', 'production'), default='production')
    pb_plan.add_argument('--engine', choices=('CYCLES', 'BLENDER_EEVEE_NEXT'), default='CYCLES')
    pb_plan.add_argument('--camera-preset', type=str, default='standard_full_body')
    pb_plan.add_argument('--lighting-preset', type=str, default='standard')
    pb_plan.add_argument('--strict-fps', action='store_true')
    pb_plan.add_argument('--assets-root', type=Path, default=None)
    pb_plan.add_argument('--output', type=Path, required=True, help='Output batch directory.')
    pb_plan.add_argument('--overwrite', action='store_true')
    pb_plan.set_defaults(func=_cmd_batch)

    pb_status = batch_sub.add_parser('status', help='Print JSON progress summary for a batch_manifest.json.')
    pb_status.add_argument('manifest', type=Path)
    pb_status.set_defaults(func=_cmd_batch)

    pb_stage = batch_sub.add_parser('stage', help='Stage per-trial .blend scenes headlessly with resume support (stage-only, never renders).')
    pb_stage.add_argument('manifest', type=Path)
    pb_stage.add_argument('--assets-root', type=Path, default=None)
    pb_stage.add_argument('--blender', type=Path, default=None)
    pb_stage.add_argument('--no-resume', action='store_true')
    pb_stage.add_argument('--dry-run', action='store_true', help='Print planned headless Blender staging commands without executing.')
    pb_stage.set_defaults(func=_cmd_batch)

    pb_meas = batch_sub.add_parser('record-measured', help='Validate post-render timing observations and write measured_events.tsv separate from planned_events.tsv.')
    pb_meas.add_argument('--manifest', type=Path, required=True)
    pb_meas.add_argument('--measurements', type=Path, required=True, help='JSON list (or {"events": [...]}) of observed trial event timings.')
    pb_meas.add_argument('--output', type=Path, required=True, help='Output path for measured_events.tsv.')
    pb_meas.add_argument('--summary-json', type=Path, default=None)
    pb_meas.add_argument('--max-delta-ms', type=float, default=None, help='Optional tolerance threshold in ms.')
    pb_meas.set_defaults(func=_cmd_batch)

    p_dry = sub.add_parser('dry-run', help='Generate a non-visual factorial recipe, trial CSV, and planned-event TSV.')
    p_dry.add_argument('--recipe', type=Path, default=None, help='Optional input recipe JSON file.')
    p_dry.add_argument('--actors', type=str, default=','.join(experiment.DEFAULT_ACTORS), help='Comma-separated actor IDs (default: C1,C2).')
    p_dry.add_argument('--environments', type=str, default=','.join(experiment.DEFAULT_ENVIRONMENTS), help='Comma-separated environment IDs (default: E1,E2).')
    p_dry.add_argument('--props', type=str, default=','.join(experiment.DEFAULT_PROPS), help='Comma-separated prop IDs (default: apple,orange).')
    p_dry.add_argument('--seed', type=int, default=experiment.DEFAULT_SEED, help='Seed for repeatable presentation order (default: 42).')
    p_dry.add_argument('--repeats', type=int, default=1, help='Number of randomized blocks across all conditions (default: 1).')
    p_dry.add_argument('--duration', type=float, default=experiment.DEFAULT_DURATION_S, help='Fixed clip duration in seconds (default: 4.0).')
    p_dry.add_argument('--fps', type=int, default=experiment.DEFAULT_FPS, help='Fixed frame rate (default: 30).')
    p_dry.add_argument('--fps-policy', choices=('strict', 'explicit_override'), default='strict', help='How to handle mismatches between recipe FPS and environment native FPS.')
    p_dry.add_argument('--asset-root', type=Path, default=None, help='Optional root directory to verify asset presence.')
    p_dry.add_argument('--inspect-glb', action='store_true', help='Inspect present actor GLBs for landmarks and planned clip.')
    p_dry.add_argument('--output', type=Path, required=True, help='Output directory for recipe.json, trials.csv, and planned_events.tsv.')
    p_dry.add_argument('--overwrite', action='store_true', help='Allow overwriting existing files in --output.')
    p_dry.set_defaults(func=_cmd_dry_run)

    # --- Environments subcommand group ---
    p_env = sub.add_parser('environments', help='List, inspect, validate, package, and install portable Stimulus Studio environments.')
    env_sub = p_env.add_subparsers(dest='env_command', required=True)

    pe_list = env_sub.add_parser('list', help='List registered standalone environments.')
    pe_list.add_argument('--suite', choices=('expanded_8', 'original_5', 'lifts_4', 'episodic_vehicles', 'custom'), default=None)
    pe_list.add_argument('--category', choices=('robot', 'human', 'child', 'general', 'custom'), default=None)
    pe_list.add_argument('--registry', type=Path, default=None, help='Optional custom BYOE registry JSON file.')
    pe_list.set_defaults(func=_cmd_env_list)

    pe_ins = env_sub.add_parser('inspect', help='Inspect an installed environment package or canonical registry entry.')
    pe_ins.add_argument('target', type=str, help='Environment ID (e.g. H01) or path to a package directory.')
    pe_ins.add_argument('--env-root', type=Path, default=None, help='Installed environments root directory.')
    pe_ins.add_argument('--registry', type=Path, default=None, help='Optional custom BYOE registry JSON file.')
    pe_ins.add_argument('--config', type=Path, default=None, help='Optional environment JSON configuration file.')
    pe_ins.set_defaults(func=_cmd_env_inspect)

    pe_val = env_sub.add_parser('validate', help='Validate dependencies, checksums, IDs, and FPS for one environment package.')
    pe_val.add_argument('target', type=str, help='Environment ID or path to an environment package directory.')
    pe_val.add_argument('--env-root', type=Path, default=None, help='Installed environments root directory.')
    pe_val.add_argument('--shared-assets', type=Path, default=None, help='Optional shared CC0 asset library root.')
    pe_val.add_argument('--recipe-fps', type=int, default=None, help='Optional target recipe FPS to check against environment native FPS.')
    pe_val.add_argument('--fps-policy', choices=('strict', 'explicit_override'), default='strict')
    pe_val.add_argument('--no-hash-check', action='store_true', help='Skip SHA-256 checksum verification.')
    pe_val.add_argument('--config', type=Path, default=None, help='Optional environment JSON configuration file.')
    pe_val.set_defaults(func=_cmd_env_validate)

    pe_vall = env_sub.add_parser('validate-all', help='Validate every installed environment package under --env-root.')
    pe_vall.add_argument('--env-root', type=Path, default=None, help='Installed environments root directory.')
    pe_vall.add_argument('--shared-assets', type=Path, default=None, help='Optional shared CC0 asset library root.')
    pe_vall.add_argument('--recipe-fps', type=int, default=None, help='Optional target recipe FPS.')
    pe_vall.add_argument('--fps-policy', choices=('strict', 'explicit_override'), default='strict')
    pe_vall.add_argument('--no-hash-check', action='store_true', help='Skip SHA-256 checksum verification.')
    pe_vall.add_argument('--config', type=Path, default=None, help='Optional environment JSON configuration file.')
    pe_vall.set_defaults(func=_cmd_env_validate_all)

    pe_pkg = env_sub.add_parser('package', help='Assemble a portable standalone or shared-library environment package.')
    pe_pkg.add_argument('env_id', type=str, help='Environment identifier (e.g. H01).')
    pe_pkg.add_argument('--source-blend', type=Path, required=True, help='Source .blend file.')
    pe_pkg.add_argument('--output', type=Path, required=True, help='Output parent directory for packaged environment.')
    pe_pkg.add_argument('--asset-root', type=Path, default=None, help='Source CC0 asset library root.')
    pe_pkg.add_argument('--dependencies-json', type=Path, default=None, help='JSON list of relative dependency paths under asset-root.')
    pe_pkg.add_argument('--metadata-json', type=Path, default=None, help='Optional JSON object with extra environment metadata.')
    pe_pkg.add_argument('--preview', type=Path, action='append', default=None, help='Preview PNG path (repeatable).')
    pe_pkg.add_argument('--shared-library', action='store_true', help='Package in shared-asset-library mode (do not copy textures into package).')
    pe_pkg.add_argument('--archive', action='store_true', help='Also create a distributable <env_id>.zip and <env_id>.zip.sha256.')
    pe_pkg.add_argument('--overwrite', action='store_true', help='Replace existing package directory/archive in --output.')
    pe_pkg.add_argument('--config', type=Path, default=None, help='Optional environment JSON configuration file.')
    pe_pkg.set_defaults(func=_cmd_env_package)

    pe_inst = env_sub.add_parser('install', help='Install an environment package directory or .zip archive into --dest.')
    pe_inst.add_argument('source', type=Path, help='Path to environment package directory or .zip archive.')
    pe_inst.add_argument('--dest', type=Path, required=True, help='Destination environments directory.')
    pe_inst.add_argument('--shared-assets', type=Path, default=None, help='Optional shared CC0 asset library directory.')
    pe_inst.add_argument('--no-verify', action='store_true', help='Skip SHA-256 integrity verification.')
    pe_inst.add_argument('--overwrite', action='store_true', help='Replace existing installed environment.')
    pe_inst.add_argument('--config', type=Path, default=None, help='Optional environment JSON configuration file.')
    pe_inst.set_defaults(func=_cmd_env_install)

    pe_props = env_sub.add_parser('props', help='List reusable CC0 common props and optional environment-native props.')
    pe_props.add_argument('--env-id', type=str, default=None, help='Optional environment ID to include environment-native props.')
    pe_props.set_defaults(func=_cmd_env_props)

    pe_cond = env_sub.add_parser('resolve-condition', help='Validate and resolve an experimental environment condition JSON.')
    pe_cond.add_argument('condition', type=Path, help='Path to input condition JSON file.')
    pe_cond.add_argument('--output', type=Path, default=None, help='Optional path to write the resolved condition JSON.')
    pe_cond.add_argument('--strict-fps', action='store_true', help='Fail instead of recording a departure when FPS differs from native environment FPS.')
    pe_cond.add_argument('--allow-camera-conflicts', action='store_true', help='Record mathematical camera constraint conflicts as departures instead of failing.')
    pe_cond.set_defaults(func=_cmd_env_resolve_condition)

    from . import counter, rig_map, motion
    cp = sub.add_parser('counter-plan', help='Print one planned 24-second counter condition.')
    cp.add_argument('condition', choices=counter.CONDITIONS)
    cp.set_defaults(func=counter.command)
    cq = sub.add_parser('counter-check', help='Check a browser submission log against its trial plan.')
    cq.add_argument('log', type=Path)
    cq.add_argument('--max-gap-ms', type=float, help='Flag browser submission intervals above this limit.')
    cq.add_argument('--max-offset-ms', type=float, help='Flag divergence of the two clocks above this limit.')
    cq.set_defaults(func=counter.command)

    rig = sub.add_parser('map-rig', help='Report canonical joints, hierarchy and clip coverage.')
    rig.add_argument('asset')
    rig.add_argument('--mapping', help='Canonical to source names or node indices, JSON')
    rig.add_argument('--skin', type=int, default=0)
    rig.add_argument('--strict', action='store_true')
    rig.set_defaults(func=rig_map.command)
    qc = sub.add_parser('motion-qc', help='Measure linear walk tracks over three cycles.')
    qc.add_argument('asset')
    qc.add_argument('--clip', default='Walk_Cycle')
    qc.add_argument('--speed', type=float, required=True, help='Forward speed in m/s along +Z')
    qc.set_defaults(func=motion.command)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except (ValueError, OSError, IndexError, KeyError, TypeError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
