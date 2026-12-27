# Copyright 2026 Stimulus Studio contributors.
# Licensed under the Apache License, Version 2.0.
"""Self-contained zero-large-asset example for researchers and journal reviewers.

Runs completely offline with Python 3.11+ standard library only (no Blender and no large
asset downloads required). Exercises:
  1. Synthetic humanoid GLB generation + strict rig mapping (`rig_map`) + gait/contact QC (`motion`, `contact`)
  2. Binary-preserving glTF identifier anonymisation (`anonymize_glb`)
  3. Portable glTF export round-trip (`portable.export`)
  4. Canonical E01-E17 environment lookup + research camera solving + variable-isolation condition audit
  5. Reproducible 2x2x2 factorial experiment dry run (`recipe.json`, `trials.csv`, `planned_events.tsv`)
"""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / 'src'
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from stimulus_studio import anonymize, contact, demo_motion, environments, experiment, motion, portable, rig_map


def run_example(output_root: Path | None = None) -> dict:
    """Execute the complete self-contained workflow and return a verified JSON summary."""
    managed_tmp = None
    if output_root is None:
        managed_tmp = tempfile.TemporaryDirectory(prefix='stimulus_studio_example_')
        root = Path(managed_tmp.name)
    else:
        root = Path(output_root).resolve()
        root.mkdir(parents=True, exist_ok=True)

    try:
        # 1. Synthetic humanoid GLB + Codex's rig_map + motion-qc + contact target check
        synth_glb = root / 'synthetic_actor.glb'
        synth_glb.write_bytes(demo_motion.fixture())
        s_doc, s_blob = portable.load_glb(synth_glb)
        rig_report = rig_map.report(s_doc, strict=True)
        dur, pose_fn = motion.sampler(s_doc, s_blob, 'Walk_Cycle')
        mqc_30 = motion.measure(dur, pose_fn, 30, 0.0)
        transfer_frames = contact.transfer((0.15, 0.8, 0.25), (0.37, 0.8, 0.26), (0.2, 1.0, 0.1), 0.04, fps=30)

        # 2. Safe glTF anonymisation round-trip (injects a synthetic non-joint name, then anonymises to C1)
        doc, blob = portable.load_glb(synth_glb)
        doc['scenes'][0]['name'] = 'PlaceholderPerson_Scene'
        doc['skins'][0]['name'] = 'PlaceholderPerson_Rig'
        named_glb = root / 'named_fixture.glb'
        portable.save_glb(named_glb, doc, blob)

        anon_glb = root / 'C1_anonymized.glb'
        anon_report = anonymize.anonymize_glb(
            named_glb,
            anon_glb,
            neutral_id='C1',
            redact_tokens=['PlaceholderPerson'],
        )

        # 3. Canonical E04 (H01) environment condition resolution & prop-swap variable isolation
        cond_orange = environments.resolve_condition(
            {
                'environment': 'E04',
                'seed': 42,
                'fps': 24,
                'camera': {'preset': 'standard_full_body', 'resolution': [3840, 2160], 'distance_m': 3.5},
                'lighting': {'preset': 'standard', 'temperature_k': 5500},
                'props': [{'id': 'target_object', 'asset': 'orange', 'anchor': 'PROP_ANCHOR_01'}],
            },
            strict_fps=True,
        )
        cond_apple = environments.resolve_condition(
            {
                'environment': 'E04',
                'seed': 42,
                'fps': 24,
                'camera': {'preset': 'standard_full_body', 'resolution': [3840, 2160], 'distance_m': 3.5},
                'lighting': {'preset': 'standard', 'temperature_k': 5500},
                'props': [{'id': 'target_object', 'asset': 'apple', 'anchor': 'PROP_ANCHOR_01'}],
            },
            strict_fps=True,
        )
        isolation = environments.audit_variable_isolation(cond_orange, cond_apple, expected_changed={'props'})
        assert isolation['ok'] is True

        # 4. Non-visual 2x2x2 factorial dry run using canonical neutral IDs (C1/ML1 x E04/E05 x apple/orange)
        spec = experiment.default_recipe_spec(
            actors=('C1', 'ML1'),
            environments=('E04', 'E05'),
            props=('apple', 'orange'),
            seed=42,
            fps=24,
        )
        dry = experiment.run_dry_run(spec, asset_root=None)
        written = experiment.write_dry_run(dry, root / 'factorial_dry_run', overwrite=True)

        summary = {
            'ok': True,
            'rig_map_ok': len(rig_report.get('missing', [])) == 0,
            'motion_qc_excursion_mm_30hz': round(float(mqc_30['pelvis_range_mm']), 3),
            'contact_transfer_frames': len(transfer_frames),
            'anonymized_bin_unchanged': anon_report['bin_buffer_unchanged'],
            'condition_environment': cond_orange['environment'],
            'camera_projected_actor_fraction': cond_orange['camera']['projected_actor_height_fraction'],
            'variable_isolation_ok': isolation['ok'],
            'factorial_conditions': dry['recipe']['condition_count'],
            'factorial_matched_pairs': dry['recipe']['matched_pair_count'],
            'timing_basis': dry['recipe']['timing_basis'],
            'fps': dry['recipe']['fixed']['fps'],
            'dry_run_files': sorted(written.keys()),
        }
        return summary
    finally:
        if managed_tmp is not None:
            managed_tmp.cleanup()


def main() -> int:
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    summary = run_example(out_dir)
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
