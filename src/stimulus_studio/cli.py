"""Command-line interface for Stimulus Studio (inspect, export, dry-run)."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from . import __version__, experiment, portable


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
        )
    result = experiment.run_dry_run(spec, asset_root=args.asset_root, inspect_glb=args.inspect_glb)
    written = experiment.write_dry_run(result, args.output, overwrite=args.overwrite)
    summary = {
        'version': __version__,
        'conditions': result['recipe']['condition_count'],
        'trials': result['recipe']['trial_count'],
        'matched_pairs': result['recipe']['matched_pair_count'],
        'timing_basis': result['recipe']['timing_basis'],
        'missing_assets': result['recipe']['asset_report']['missing_count'],
        'ready_to_render': result['recipe']['asset_report']['ready_to_render'],
        'recipe_sha256': result['recipe']['recipe_sha256'],
        'outputs': {k: str(v) for k, v in written.items()},
    }
    print(json.dumps(summary, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog='stimulus-studio',
        description='Stimulus Studio: portable glTF 2.0 inspection/export and non-visual factorial experiment dry runs.',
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

    p_dry = sub.add_parser('dry-run', help='Generate a non-visual 2x2x2 factorial recipe, trial CSV, and planned-event TSV.')
    p_dry.add_argument('--recipe', type=Path, default=None, help='Optional input recipe JSON file.')
    p_dry.add_argument('--actors', type=str, default=','.join(experiment.DEFAULT_ACTORS), help='Comma-separated actor IDs (default: C1,C2).')
    p_dry.add_argument('--environments', type=str, default=','.join(experiment.DEFAULT_ENVIRONMENTS), help='Comma-separated environment IDs (default: E1,E2).')
    p_dry.add_argument('--props', type=str, default=','.join(experiment.DEFAULT_PROPS), help='Comma-separated prop IDs (default: apple,orange).')
    p_dry.add_argument('--seed', type=int, default=experiment.DEFAULT_SEED, help='Seed for repeatable presentation order (default: 42).')
    p_dry.add_argument('--repeats', type=int, default=1, help='Number of randomized blocks across all conditions (default: 1).')
    p_dry.add_argument('--duration', type=float, default=experiment.DEFAULT_DURATION_S, help='Fixed clip duration in seconds (default: 4.0).')
    p_dry.add_argument('--fps', type=int, default=experiment.DEFAULT_FPS, help='Fixed frame rate (default: 30).')
    p_dry.add_argument('--asset-root', type=Path, default=None, help='Optional root directory to verify asset presence.')
    p_dry.add_argument('--inspect-glb', action='store_true', help='Inspect present actor GLBs for landmarks and planned clip.')
    p_dry.add_argument('--output', type=Path, required=True, help='Output directory for recipe.json, trials.csv, and planned_events.tsv.')
    p_dry.add_argument('--overwrite', action='store_true', help='Allow overwriting existing files in --output.')
    p_dry.set_defaults(func=_cmd_dry_run)

    from . import rig_map, motion
    rig = sub.add_parser("map-rig", help="Report canonical joints, hierarchy and clip coverage.")
    rig.add_argument("asset")
    rig.add_argument("--mapping", help="Canonical to source names or node indices, JSON")
    rig.add_argument("--skin", type=int, default=0)
    rig.add_argument("--strict", action="store_true")
    rig.set_defaults(func=rig_map.command)
    qc = sub.add_parser("motion-qc", help="Measure linear walk tracks over three cycles.")
    qc.add_argument("asset")
    qc.add_argument("--clip", default="Walk_Cycle")
    qc.add_argument("--speed", type=float, required=True, help="Forward speed in m/s along +Z")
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
