# Stimulus Studio

**Stimulus Studio** is open-source Python research software (Apache-2.0) for building portable glTF 2.0 (`.glb`) character exports and planning reproducible factorial stimulus experiments without requiring proprietary render pipelines or bundled binary assets.

> **Development status (`0.1.0-dev`):** This repository contains standalone software modules, tests, and documentation under active early development. No character, robot, or environment assets are distributed here. Automated tests verify software contracts only and do **not** establish perceived realism, behavioural equivalence, or experimental validity.

## What this software does

1. **Portable glTF 2.0 inspection and export (`stimulus_studio.portable`)**
   - Strictly validates self-contained binary glTF 2.0 (`.glb`) files (rejecting truncated chunks, malformed JSON, and external buffer or image URIs).
   - Inspects rig bones, landmark coverage (`hips`, `head`, `left_hand`, `right_hand`, `left_foot`, `right_foot`), morph targets, embedded image count, and embedded animation clips.
   - Bakes rest-pose and animation-channel joint scale/length adjustments without mutating samplers shared across multiple joints, hides mesh nodes while pruning orphaned weight channels, applies PBR colour/roughness/metallic updates, embeds validated PNG texture maps, and writes outputs atomically without overwriting existing files.
   - Produces deterministic SHA-256 checksums and structural inventory checks before finalizing output.
   - Pure Python 3.11+ standard library; no Blender installation is required for `inspect` or `export`.

2. **Non-visual factorial experiment recipes and dry runs (`stimulus_studio.experiment`)**
   - Crosses generic actors (`C1`, `C2`), environments (`E1`, `E2`), and props (`apple`, `orange`) into an 8-condition (`C01`–`C08`) factorial design with fixed camera, lighting, duration, frame rate, motion clip, and zero-based event timing.
   - Generates repeatable seeded presentation orders, stable condition IDs and SHA-256 hashes, single-factor matched-pair controlled-difference audits (12 pairs for 2×2×2), and missing-asset reports.
   - Writes `recipe.json`, `trials.csv`, and `planned_events.tsv` using zero-based frames and exact seconds.
   - Works completely offline without any private assets, renderer, or motion engine. All dry-run event timings are explicitly marked `timing_basis = planned` and are **never** described as measured.

3. **Optional Blender 4.5 placement helper (`scripts/place_in_blender.py`)**
   - Standalone script for importing a portable `.glb` into a fresh `.blend` file in Blender 4.5, isolating a chosen NLA clip, applying placement coordinates, and recording condition metadata.

## Installation

Requires **Python 3.11 or newer** (no runtime third-party dependencies).

```bash
git clone https://github.com/brodie-neuro/stimulus-studio.git
cd stimulus-studio
python -m pip install -e ".[dev]"
```

For completely offline environments (when `setuptools` is already installed locally), install with:

```bash
python -m pip install --no-build-isolation --no-deps -e .
```

Or run directly from source without installing:

```bash
PYTHONPATH=src python -m stimulus_studio dry-run --output ./dry_run_example --seed 42
```

## Quickstart

### 1. Run a non-visual 2×2×2 experiment dry run (no assets required)

```bash
stimulus-studio dry-run --output ./dry_run_example --seed 42
```

This creates three deterministic files in `./dry_run_example`:
- `recipe.json` — full factorial specification, 8 stable conditions (`C01`–`C08`), 12 single-factor controlled-difference checks, seeded presentation schedule, and missing-asset report.
- `trials.csv` — trial table in seeded presentation order with zero-based planned onset/contact/end frames and seconds.
- `planned_events.tsv` — tab-separated planned event log (`timing_basis = planned`) in zero-based frames and seconds.

To verify asset presence against your own local directory (using relative paths `actors/C1.glb`, `environments/E1.blend`, `props/apple.glb`, etc.):

```bash
stimulus-studio dry-run --output ./dry_run_checked --seed 42 --asset-root ./my_assets --inspect-glb
```

### 2. Inspect a self-contained `.glb` file

```bash
stimulus-studio inspect path/to/actor.glb
```

### 3. Export a modified portable `.glb`

```bash
stimulus-studio export source.glb modified.glb --settings settings.json
```

### 4. Python API example

```python
from stimulus_studio import default_recipe_spec, run_dry_run

spec = default_recipe_spec(
    actors=("C1", "C2"),
    environments=("E1", "E2"),
    props=("apple", "orange"),
    seed=42,
)
result = run_dry_run(spec)
print(result["recipe"]["condition_count"])      # 8
print(result["recipe"]["matched_pair_count"])   # 12
print(result["recipe"]["timing_basis"])         # "planned"
```

### 5. Optional Blender 4.5 placement helper

If Blender 4.5 is installed on your PATH:

```bash
blender --background --factory-startup --disable-autoexec -t 2 \
  --python-exit-code 1 --python scripts/place_in_blender.py -- \
  actor.glb placed.blend Walk_Cycle 0 0 0 0
```

## Running the test suite

All automated tests use minimal synthetic in-memory glTF 2.0 fixtures created in temporary directories and require no external assets or Blender installation:

```bash
pytest -v
```

## Documentation

- [Development Roadmap](ROADMAP.md)
- [Architecture Overview](docs/architecture.md)
- [Technical and Scientific Limitations](docs/limitations.md)
- [Provenance, Licensing, and AI Assistance Disclosure](PROVENANCE.md)
- [Contributing Guide](CONTRIBUTING.md)
- [Changelog](CHANGELOG.md)

## License

Licensed under the [Apache License, Version 2.0](LICENSE).

## Motion tools

[Map a skeleton, check motion and generate prop targets](docs/motion.md) with a synthetic example.
