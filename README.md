# Stimulus Studio

**Stimulus Studio** is open-source Python research software (Apache-2.0) for building portable glTF 2.0 (`.glb`) character exports, managing and standardizing standalone Blender 4.5+ environments, running rig/gait QC, and planning reproducible factorial stimulus experiments without proprietary render pipelines or bundled binary assets inside Git history.

> **Development status (`0.4.0`):** Standalone software modules, tests, provenance manifests, and documentation are maintained publicly here; large `.blend` environments and CC0 texture archives are published separately as SHA-256-verified [GitHub Release assets](https://github.com/brodie-neuro/stimulus-studio/releases). Automated tests verify software, geometric, and checksum contracts only and do **not** establish perceived realism, behavioural equivalence, or experimental validity.

## What this software does

1. **Standalone Environment Registry, Packaging & Condition Control (`stimulus_studio.environments`)**
   - Canonical registry of **17 actor-free editable Blender 4.5+ environments** (Expanded 8: `R01`–`R03`, `H01`–`H02`, `K01`–`K03`; Original 5: `S01`–`S05`; Four Lifts: `L01`–`L04`) plus Bring-Your-Own-Environment (`--registry`) support.
   - Portable standalone (`environment_id/` + `assets/` + `checksums.sha256` + `LICENSES/`) and deduplicated shared-asset-library packaging & installation, with cross-platform `pathlib` paths (supporting spaces), Blender auto-detection, zip-slip protection, and offline verification.
   - Standardised right-handed metre staging (`ACTOR_SPAWN_01..03`, `ACTOR_EXIT_01`, `PROP_ANCHOR_01..03`, `INTERACTION_*`, `WALKABLE_AREA`, `COLLISION_VOLUME`) with generic geometric cylinder proxy clearance checks (zero production characters).
   - Standardised research camera solver (`CAMERA_STANDARD`, `CAMERA_WIDE`, `CAMERA_MEDIUM`, `CAMERA_CLOSE` at `2.0 m`, production `3840×2160`, preview `1440×810`) holding projected actor height constant across environments and explicitly reporting mathematical constraint conflicts.
   - Reusable CC0 procedural common prop library (`apple`, `orange`, `mug`, `glass`, `book`, `ball`, `key`, `screwdriver`, `box`, `bottle`), 35 Blender-tested environment prop controls, isolated Kelvin/intensity lighting, and declarative JSON experimental conditions with explicit `departures` logging and `audit_variable_isolation()`.

2. **Portable glTF 2.0 inspection and export (`stimulus_studio.portable`)**
   - Strictly validates self-contained binary glTF 2.0 (`.glb`) files, inspects rig bones/landmarks/morphs/clips, bakes rest-pose and animation-channel joint scale/length adjustments without mutating shared samplers, updates PBR materials and embedded PNG maps, and writes atomically with SHA-256 checksums.

3. **Non-visual factorial experiment recipes and dry runs (`stimulus_studio.experiment`)**
   - Crosses generic actors (`C1`, `C2`), environments (`E1`, `E2` or registered IDs), and props (`apple`, `orange`) into deterministic factorial designs with explicit recipe-vs-environment FPS consistency checking (`strict` and `explicit_override`), repeatable seeded schedules, controlled-difference audits, and zero-based `planned` CSV/JSON/TSV outputs (never labelled `measured`).

4. **Motion & rig QC tools (`stimulus_studio.rig_map`, `motion`, `contact`)**
   - [Map a skeleton, check motion and generate prop targets](docs/motion.md) with a synthetic example (`map-rig`, `motion-qc`).

5. **Optional Blender 4.5+ helper scripts (`scripts/`)**
   - `scripts/standardize_environment.py` — adds non-rendering staging markers & research cameras, sanitizes packed paths, and benchmarks any `.blend`.
   - `scripts/apply_condition.py` — applies a condition JSON (props, lighting, doors, camera, optional generic proxy) to a packaged environment read-only and saves a fresh `.blend`.
   - `scripts/place_in_blender.py` — imports a researcher-supplied portable `.glb` actor into a `.blend` with NLA clip isolation.

## Installation

Requires **Python 3.11 or newer** (no runtime third-party dependencies). See the full [Non-Specialist Installation Guide](docs/installation_guide.md).

```bash
git clone https://github.com/brodie-neuro/stimulus-studio.git
cd stimulus-studio
python -m pip install -e ".[dev]"
```

For completely offline environments (when `setuptools` is already installed locally):

```bash
python -m pip install --no-build-isolation --no-deps -e .
```

## Quickstart

### 1. List, install, and validate standalone environments

```bash
stimulus-studio environments list
stimulus-studio environments install stimulus-studio-env-H01-v0.4.0.zip --dest "./envs"
stimulus-studio environments validate H01 --env-root "./envs" --recipe-fps 24
stimulus-studio environments resolve-condition examples/condition_h01_orange.json
```

### 2. Run a non-visual 2×2×2 experiment dry run (no assets required)

```bash
stimulus-studio dry-run --output ./dry_run_example --seed 42
```

To align a recipe explicitly with native 24 FPS Blender environments:

```bash
stimulus-studio dry-run --environments H01,H02 --fps 24 --output ./dry_run_24fps --seed 42
```

### 3. Inspect or export a self-contained `.glb` file

```bash
stimulus-studio inspect path/to/actor.glb
stimulus-studio export source.glb modified.glb --settings settings.json
```

### 4. Running the automated test suite

All core tests use synthetic in-memory fixtures and require no external assets or Blender installation (optional Blender integration tests auto-run when Blender 4.5+ is detected and skip cleanly otherwise):

```bash
pytest -v
```

## Documentation

- [Standalone Environment Catalogue & Benchmarks](docs/environments_catalogue.md)
- [Non-Specialist Installation Guide](docs/installation_guide.md)
- [Environments Technical API & CLI Reference](docs/environments_api.md)
- [Bring-Your-Own-Environment (BYOE) & Prop Manipulation Tutorials](docs/byoe_and_tutorials.md)
- [Reproducibility Procedures & Scientific Rationale](docs/reproducibility_and_rationale.md)
- [Environment Licensing & Provenance Audit](docs/environment_licenses.md) · [`ASSET_MANIFEST.json`](ASSET_MANIFEST.json) · [`ASSET_MANIFEST.csv`](ASSET_MANIFEST.csv) · [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)
- [Architecture Overview](docs/architecture.md)
- [Technical and Scientific Limitations](docs/limitations.md)
- [Motion & Rig Mapping Guide](docs/motion.md)
- [Development Roadmap](ROADMAP.md)
- [Provenance, Licensing, and AI Assistance Disclosure](PROVENANCE.md)
- [Contributing Guide](CONTRIBUTING.md)
- [Changelog](CHANGELOG.md)
- [Citation Metadata](CITATION.cff)

## Citation

If you use Stimulus Studio or its standalone environment packages in academic work, please cite the software using [`CITATION.cff`](CITATION.cff) and record both the software release tag and the SHA-256 checksums of any environment archives used.

## License

- Original software, scripts, metadata schemas, documentation, and procedural graphics: [Apache License, Version 2.0](LICENSE).
- Third-party PBR textures, HDRIs, and photogrammetry models in distributed environment archives: **CC0 1.0 Universal** (see [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) — never relicensed as Apache-2.0).
