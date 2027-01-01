# Stimulus Studio

**Stimulus Studio** is an open-source, modular Python research software platform (**Apache-2.0**) for constructing controlled, reproducible 3D experimental stimuli: inspecting, anonymising, and exporting portable glTF 2.0 (`.glb`) characters; managing and standardizing standalone Blender 4.5+ environments; running humanoid rig mapping and gait/contact QC; manipulating environmental variables in isolation; and generating deterministic factorial experimental designs.

> **Version `0.7.0` — Consolidated Authoritative Public Repository (19 Standalone Environments)**
> This repository consolidates the Stimulus Studio software, schemas, manifests, tests, portable localhost Studio UI, and documentation into one public home, while distributing large `.blend` environments (`v0.4.0`: `E01`–`E17`; `v0.7.0`: `E18`–`E19`) and cleared neutral character archives (`v0.5.0`: `C1`, `ML1`, `ML2`) separately via SHA-256-verified [GitHub Releases](https://github.com/brodie-neuro/stimulus-studio/releases).
> Automated verification checks software, geometric, kinematic, and checksum contracts only and does **not** establish perceived realism or empirical behavioural validity (see [`VALIDATION.md`](VALIDATION.md)).

## Planning a counter encounter

Run `python -m stimulus_studio counter-plan blue` to print a planned 24-second encounter. Choose `coral` for an unexpected object, or compare `staffed` with `empty` for two silent visits. Use `counter-check` on an exported browser log to check elapsed time, clock drift and gaps. See [the protocol and timing checks](docs/COUNTER_TRIALS.md).

**Hardware scope** — The planner and log checker run with Python 3.11+ and its standard library. The separate 3D preview has been exercised on one Windows laptop with 16 GB RAM, Intel Iris Xe graphics and Edge with WebGL 2 enabled. Its two-actor café used about **0.138 GB of files**. Playback varied considerably under load. See [measured memory and timing limits](docs/COUNTER_TRIALS.md#hardware-and-delivery) before using live 3D for an experiment. This repository distributes the protocol and software. The private models, room and voices are excluded.

## Capability Status Overview

| Capability | Status | Entry Point / Documentation |
| --- | --- | --- |
| **Bring Your Own Environment (BYOE)** & 19 standardized CC0 Blender environments (`E01`–`E19` / `R01`–`L04`, `H03`–`H04`) | **Implemented** | `stimulus-studio environments ...`, [`BYOE.md`](BYOE.md), [Release `v0.4.0`](https://github.com/brodie-neuro/stimulus-studio/releases/tag/v0.4.0), [Release `v0.7.0`](https://github.com/brodie-neuro/stimulus-studio/releases/tag/v0.7.0) |
| **Bring Your Own Character (BYOC)** GLB inspection, portable export & binary-preserving anonymisation | **Implemented** | `inspect`, `export`, `anonymize-glb`, [`BYOC.md`](BYOC.md) |
| **Cleared Modular Neutral Characters** (`C1`, `ML1`, `ML2`; 88 mapped joints + 4 scarf accessory controls on `C1`; 22-clip current inventory) | **Implemented** | `stimulus-studio characters ...`, [`ASSET_DISTRIBUTION.md`](ASSET_DISTRIBUTION.md), Release `v0.5.0` |
| **Humanoid Rig Mapping & Gait/Contact QC** (`rig_map`, `motion`, `contact`) | **Implemented** | `map-rig`, `motion-qc`, [`docs/motion.md`](docs/motion.md) |
| **Interchangeable Props, Camera Calibration & Isolated Condition Control** | **Implemented** | `environments props`, `environments resolve-condition`, `scripts/apply_condition.py` |
| **Reproducible Factorial Experiment Planning & Explicit FPS Validation** | **Implemented** | `dry-run` (`recipe.json`, `trials.csv`, `planned_events.tsv`), [`experiments/`](experiments/README.md) |
| **Selective One-Command Asset Fetcher** (`E01`–`E19`, `C1`, `ML1`, `ML2`) | **Implemented** | `stimulus-studio fetch E18 E19 ML1 --dest ./study_assets` (SHA-256 verified) |
| **Multi-Trial Batch Planner, Remote GPU Scripts & Measured Timing Logs** | **Implemented** | `stimulus-studio batch {plan,stage,status,record-measured}` (`local_render_enabled: false`) |
| **Portable Localhost Researcher Studio UI** | **Implemented (Core)** | `stimulus-studio studio --assets-root ./study_assets` ([`studio/`](studio/README.md)) — asset status, preview PNGs, visual condition diff & batch queue; WebGL 3D viewport planned |
| **Facial Expression / Gaze Authoring & Object-Grasp Composition** | **Partially Implemented** | Morph preservation & `contact.py` transfer frames implemented; high-level researcher scripting API & full grasp solver planned |
| **Multi-Trial Batch Render Orchestration & Measured-Timing Extraction** | **Implemented (Plan/Stage/Export/Measured Log)** | `stimulus-studio batch` stages `.blend` trials headlessly, exports remote GPU `render_batch.sh`/`.ps1` scripts (zero local render), and validates `measured_events.tsv`; live video-PTS extraction plugin planned |

## Quickstart (Zero Large Asset Downloads Required)

Requires **Python 3.11+** (zero third-party runtime dependencies). See [`INSTALLATION.md`](INSTALLATION.md) and [`RESEARCHER_QUICKSTART.md`](RESEARCHER_QUICKSTART.md).

```bash
git clone https://github.com/brodie-neuro/stimulus-studio.git
cd stimulus-studio
python -m pip install -e ".[dev]"

# Run the complete offline reviewer/researcher example (< 15 s, no downloads, no Blender)
python examples/run_self_contained_example.py

# Run the automated test suite
pytest -v
```

### Common CLI Workflows

```bash
# List all 17 standalone environments (canonical E01-E17 and suite IDs R01-L04)
stimulus-studio environments list

# List public-release-eligible neutral characters (C1, ML1, ML2) and the 22-clip inventory
stimulus-studio characters list --public-only

# Install and checksum-verify one environment package offline
stimulus-studio environments install stimulus-studio-env-R01-v0.4.0.zip --dest "./envs"
stimulus-studio environments validate E01 --env-root "./envs" --recipe-fps 24

# Resolve a declarative environmental condition JSON (props, Kelvin lighting, 4K/2.0m camera)
stimulus-studio environments resolve-condition examples/condition_h01_orange.json --strict-fps

# Generate a deterministic 2x2x2 factorial dry run (explicitly marked timing_basis="planned")
stimulus-studio dry-run --actors C1,ML1 --environments E01,E04 --props apple,orange --fps 24 --seed 42 --output ./study_plan

# Inspect, anonymise, map rig, and run gait QC on any self-contained .glb character
stimulus-studio inspect path/to/actor.glb
stimulus-studio map-rig path/to/actor.glb --strict
stimulus-studio motion-qc path/to/actor.glb --clip Walk_Cycle --speed 1.07
stimulus-studio anonymize-glb raw.glb C9.glb --neutral-id C9 --redact "PersonalName"

# One-command selective asset download & SHA-256 verification (environments + cleared characters)
stimulus-studio fetch E01 ML1 --dest ./study_assets

# Plan a multi-trial factorial batch + remote GPU render scripts (zero local rendering)
stimulus-studio batch plan --actors C1,ML1 --environments E01,E04 --props apple,orange --fps 24 --profile production --output ./study_batch

# Validate post-render observed timings separately from planned_events.tsv
stimulus-studio batch record-measured --manifest ./study_batch/batch_manifest.json --measurements observed.json --output ./study_batch/measured_events.tsv

# Launch the portable pure-Python localhost Studio interface (never auto-opens external executables)
stimulus-studio studio --host 127.0.0.1 --port 8765 --assets-root ./study_assets
```

## Repository Organisation

```text
stimulus-studio/
├── src/stimulus_studio/   # Core Python 3.11+ package (portable, anonymize, characters, environments, experiment, rig_map, motion, contact, cli)
├── studio/                # Portable localhost-only researcher web interface (Python stdlib + HTML/JS)
├── characters/            # Neutral character catalog manifest (C1..C6, ML1, ML2)
├── environments/          # Canonical 17-environment catalog manifest (E01-E17 / R01-L04)
├── motions/               # Current 22-clip embedded animation inventory (honest scope metadata)
├── props/                 # Reusable CC0 procedural common prop library (10 primitives)
├── materials/             # PBR CC0 material & shader provenance guide
├── schemas/               # JSON Schema Draft 2020-12 definitions for manifests, conditions & recipes
├── examples/              # Zero-download self-contained example + example condition JSONs
├── experiments/           # Anonymised factorial condition CSV template & workflow guide
├── scripts/               # Optional headless Blender 4.5+ helpers (standardize, apply_condition, place_in_blender)
├── benchmarks/            # Measured Blender 4.5.17 geometry, dependency & package benchmarks
├── tests/                 # Synthetic pure-Python pytest suite + optional Blender integration tests
├── docs/                  # Detailed tutorials, API reference, catalogue & scientific rationale
└── paper/                 # SoftwareX / JOSS manuscript workspace
```

## Authoritative Documentation

### Core Consolidated Guides
- [`INSTALLATION.md`](INSTALLATION.md) — Cross-platform Windows, Linux, and macOS installation (online & offline)
- [`RESEARCHER_QUICKSTART.md`](RESEARCHER_QUICKSTART.md) — End-to-end researcher walkthrough (zero-download + selective asset install)
- [`ARCHITECTURE.md`](ARCHITECTURE.md) — Modular software, asset, schema, and Studio architecture
- [`ASSET_DISTRIBUTION.md`](ASSET_DISTRIBUTION.md) — Modular GitHub Release download sizes, SHA-256 table, and standalone vs. shared-library storage
- [`ASSET_LICENSES.md`](ASSET_LICENSES.md) — Component-by-component licence & redistribution eligibility matrix
- [`BYOC.md`](BYOC.md) — Bring Your Own Character contract, `map-rig`, `motion-qc`, and `anonymize-glb`
- [`BYOE.md`](BYOE.md) — Bring Your Own Environment contract, coordinate staging, and packaging
- [`VALIDATION.md`](VALIDATION.md) — Automated verification matrix, real defects caught, and scientific scope limits
- [`REPOSITORY_CONSOLIDATION.md`](REPOSITORY_CONSOLIDATION.md) — Public consolidation record and explicitly excluded local components
- [`PUBLICATION_READINESS.md`](PUBLICATION_READINESS.md) — Honest SoftwareX (primary) and JOSS (alternative) readiness checklist

### Detailed Technical References & Governance
- [`docs/environments_catalogue.md`](docs/environments_catalogue.md) · [`docs/environments_api.md`](docs/environments_api.md) · [`docs/byoe_and_tutorials.md`](docs/byoe_and_tutorials.md) · [`docs/reproducibility_and_rationale.md`](docs/reproducibility_and_rationale.md)
- [`docs/motion.md`](docs/motion.md) · [`docs/limitations.md`](docs/limitations.md) · [`docs/environment_licenses.md`](docs/environment_licenses.md)
- [`LICENSE`](LICENSE) · [`NOTICE`](NOTICE) · [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) · [`PROVENANCE.md`](PROVENANCE.md) · [`ASSET_MANIFEST.json`](ASSET_MANIFEST.json) · [`ASSET_MANIFEST.csv`](ASSET_MANIFEST.csv)
- [`ROADMAP.md`](ROADMAP.md) · [`CONTRIBUTING.md`](CONTRIBUTING.md) · [`CHANGELOG.md`](CHANGELOG.md) · [`CITATION.cff`](CITATION.cff)

## Citation & Licensing

- **Original software, scripts, schemas, portable UI, procedural graphics, and documentation:** [Apache License, Version 2.0](LICENSE) (see [`NOTICE`](NOTICE)).
- **Third-party assets:** Never relicensed as Apache-2.0; every external texture, HDRI, photogrammetry mesh, rig, weight, and motion clip notice retains its original upstream licence documented in [`ASSET_LICENSES.md`](ASSET_LICENSES.md) and [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).
- **Citation:** Use [`CITATION.cff`](CITATION.cff) and record the exact software release tag plus the SHA-256 digests of every environment and character archive used.
