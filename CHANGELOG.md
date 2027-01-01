# Changelog

All notable changes to Stimulus Studio will be documented in this file.

## Unreleased

- Added a reproducible counter encounter with two paired comparisons, a Python planner and matching browser module.
- Added browser submission log checks for incomplete runs, missing cues, stalls and clock differences. Documented one laptop pilot and its timing limitations.

## [0.7.0] - 2026-12-27

### Added
- **Two mundane everyday episodic-memory vehicle environments (`episodic_vehicles` suite, bringing canonical catalogue from 17 → 19):**
  - **`E18` (`H03` — Suburban Driveway and Parked Hatchback, Morning Departure):** British residential brick-and-render semi-detached house with hinged front door (`H03_Front_Door`), sculpted 5-door hatchback (`H03_Car_*` with hinged driver door, boot hatch, bonnet hood, and `5.5 m` unobstructed reverse corridor onto quiet street), flat `Z = 0.000` driveway, 360° horizon enclosure, 156 verified CC0 maps, 5 Blender-verified interactive controls (`stimulus-studio-env-H03-v0.7.0.zip`, `751.0 MB`).
  - **`E19` (`H04` — Quiet Surface Car Park and Target Bay):** Weathered tarmac car park with smooth stenciled bay numerals, open flanking bays around target hatchback (`H04_Car_*` with hinged door/boot/bonnet + `4.5 m` reverse lane), movable shopping trolley (`H04_Trolley_Root`), pedestrian apron, trolley return shelter, neutral retail facade, 117 verified CC0 maps, 5 Blender-verified interactive controls (`stimulus-studio-env-H04-v0.7.0.zip`, `512.13 MB`).
- Added `hinge_x` constraint math in `stimulus_studio.environments.props` and `scripts/apply_condition.py` for upward-opening vehicle boot hatches and bonnets, plus pinned `v0.7.0` SHA-256 fetch metadata for `E18`/`H03` and `E19`/`H04` in `stimulus_studio.fetch`.

## [0.6.0] - 2026-12-27

### Added
- `stimulus_studio.fetch` & `stimulus-studio fetch`: one-command selective downloader for individual verified environment archives (`E01`–`E17` / `R01`–`L04` from `v0.4.0`) and cleared neutral characters (`C1`, `ML1`, `ML2` from `v0.5.0`), with pinned SHA-256 + sidecar verification, `--dry-run`, `--source-dir` offline mirror support, zip-slip protection, and automatic package/rig verification.
- `stimulus_studio.batch` & `stimulus-studio batch {plan, stage, status, record-measured}`: automated multi-trial batch scene & remote GPU render orchestrator (strictly `local_render_enabled: false` — never renders locally), generating resumable `batch_manifest.json`, per-trial condition JSONs, portable `render_batch.sh` / `render_batch.ps1` scripts (`preview` `1440×810` and `production` `3840×2160` profiles), and post-render `measured_events.tsv` validation with frame/ms deltas strictly separated from `planned_events.tsv`.
- Portable Studio UI (`studio/`) usability upgrade: 4-tab researcher layout adding installed-asset status & fetch commands (`GET /api/assets/status`), sandboxed preview PNG serving (`GET /api/previews/<env_id>/<file>.png`), side-by-side visual variable-isolation condition diffing (`POST /api/environments/diff-conditions`), and interactive remote GPU batch planning (`POST /api/batch/plan`).
- Complete author citation metadata (**Brodie Mangan**, ORCID `0009-0002-8466-5423`, **Memory Lab, Hebrew University of Jerusalem**) in `CITATION.cff`, `pyproject.toml`, and `paper/paper.md`.

## [0.5.0] - 2026-12-27

### Added
- **Unified public repository consolidation:** Established `brodie-neuro/stimulus-studio` as the single authoritative public research software repository while preserving the legacy private repository (`memory-lab-stimuli`) strictly private and untouched (no raw private Git history merged).
- `stimulus_studio.anonymize` & `stimulus-studio anonymize-glb`: pure-Python binary-preserving glTF 2.0 identifier anonymiser and personal-name leak scanner (preserves BIN chunk bit-for-bit and keeps all mapped skeletal joint names intact).
- `stimulus_studio.characters` & `stimulus-studio characters {list, inspect}`: neutral character roster (`C1`–`C6`, `ML1`, `ML2`), explicit accessory-structure documentation (`C1` has 88 mapped skeletal joints + 4 scarf accessory controls), and honest 22-clip current animation inventory metadata.
- Canonical neutral environment IDs (`E01`–`E17`) aliased 1-to-1 with existing suite IDs (`R01`–`L04`) across `registry`, `placement`, `props`, `conditions`, and `experiment` (full backwards compatibility preserved).
- Portable pure-Python localhost Studio interface (`studio/server.py`, `studio/static/{index.html,app.js}`, `stimulus-studio studio`) with strict loopback binding and cross-origin `403` protection (never auto-opens external executables).
- Structured repository layout and machine-readable manifests: `NOTICE`, `schemas/*.schema.json` (5 Draft 2020-12 schemas), `characters/`, `environments/`, `motions/`, `props/`, `materials/`, `experiments/example_factorial_conditions.csv`, `benchmarks/environment_benchmarks.json`, and `paper/` (SoftwareX/JOSS manuscript starter).
- Zero-download offline reviewer/researcher example (`examples/run_self_contained_example.py`) exercising `rig_map`, `motion`, `contact`, `anonymize_glb`, `environments`, and `experiment` dry-run in one script.
- Ten consolidated root deliverables: `REPOSITORY_CONSOLIDATION.md`, `ARCHITECTURE.md`, `ASSET_DISTRIBUTION.md`, `ASSET_LICENSES.md`, `INSTALLATION.md`, `RESEARCHER_QUICKSTART.md`, `BYOC.md`, `BYOE.md`, `VALIDATION.md`, and `PUBLICATION_READINESS.md`.
- Modular cleared neutral character Release `v0.5.0` archives (`C1`, `ML1`, `ML2` + `.sha256` checksums).

### Changed
- Expanded `THIRD_PARTY_NOTICES.md` and `PROVENANCE.md` with Google GNM v4 (Apache-2.0 + MIT tongue), Meta MHR (Apache-2.0), Microsoft Rocketbox (MIT), CMU Mocap (NSF EIA-0196217), and 100STYLE (CC-BY-4.0 reference) notices.
- Extended CI workflow with self-contained example execution, neutral character CLI check, JSON schema validation, and automated personal-name/private-path leak scanning.

## [0.4.0] - 2026-12-27

### Added
- `stimulus_studio.environments.props`: reusable CC0 1.0 procedural common prop catalog (`apple`, `orange`, `mug`, `glass`, `book`, `ball`, `key`, `screwdriver`, `box`, `bottle`), environment-native prop descriptors with constrained hinge/slide math, and strict `controls_tested` gating.
- `stimulus_studio.environments.lighting`: blackbody Kelvin-to-RGB conversion, time-of-day presets, intensity scaling, and isolated lighting resolution.
- `stimulus_studio.environments.conditions`: reproducible JSON experimental condition resolver, explicit `departures` log, deterministic `condition_sha256`, and `audit_variable_isolation()`.
- `scripts/apply_condition.py`: headless Blender 4.5+ condition applier and prop/door control verifier.
- CLI subcommands `stimulus-studio environments props` and `stimulus-studio environments resolve-condition`.
- Complete documentation suite (`docs/environments_catalogue.md`, `docs/installation_guide.md`, `docs/environments_api.md`, `docs/byoe_and_tutorials.md`, `docs/reproducibility_and_rationale.md`) and example condition JSONs under `examples/`.
- Independently downloadable, SHA-256-verified standalone environment packages (all 17 environments) published as GitHub Release `v0.4.0` assets.

### Fixed
- Refined `E06` (`K01` Montessori Playroom) `ACTOR_SPAWN_01` from candidate `(0.0, -0.5, 0.013)` (33 mm rug-edge seam spread) to verified flat rug center `(0.0, -0.45, 0.013)` (`0.000 m` spread, 0 collisions).
- Verified all 35/35 declared environment-native interactive prop controls across all 17 environments in headless Blender 4.5.17.

## [0.3.0] - 2026-12-27

### Added
- `stimulus_studio.environments.placement`: metre-scale coordinate conventions, 11 standard non-rendering markers, floor-contact checks, and generic cylinder proxy standing-volume clearance evaluation across all 17 environments.
- `stimulus_studio.environments.cameras`: standardized experimental camera rig (`CAMERA_STANDARD`, `CAMERA_WIDE`, `CAMERA_MEDIUM`, `CAMERA_CLOSE` at `2.0 m`, production `3840×2160`, preview `1440×810`), 4×4 world & 3×3 intrinsics matrices, constant projected actor height, and explicit `CameraConstraintConflict` reporting.
- `scripts/standardize_environment.py`: headless Blender 4.5+ standardization, packed-path sanitization, CC0 texture relinking (reducing `L01`–`L04` `.blend` sizes from ~255 MB each to ~3 MB), and per-environment benchmarking.

## [0.2.0] - 2026-12-27

### Added
- `stimulus_studio.environments` core modules (`registry`, `loader`, `manifest`, `validation`, `packaging`) and `stimulus-studio environments {list, inspect, validate, validate-all, package, install}` CLI commands.
- Verified provenance manifests (`ASSET_MANIFEST.json`, `ASSET_MANIFEST.csv`, `THIRD_PARTY_NOTICES.md`, `docs/environment_licenses.md`) across 90 Poly Haven CC0 1.0 asset sets (including all 9 previously unmanifested sets) and original Apache-2.0 procedural graphics.
- Explicit frame-rate consistency validation (`strict` and `explicit_override` policies) resolving the 30 FPS recipe default vs. 24 FPS Blender environment mismatch without silent timing changes.
- Merged `map-rig` and `motion-qc` humanoid rig mapping and gait/contact tools (PR #7).

## [0.1.0-dev] - 2026-12-26

### Added
- Initial public software-only repository structure with Apache-2.0 licence, `stimulus_studio.portable`, `stimulus_studio.experiment`, `stimulus_studio.cli`, `scripts/place_in_blender.py`, synthetic `pytest` suite, and cross-platform CI.
