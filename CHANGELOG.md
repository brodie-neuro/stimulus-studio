# Changelog

All notable changes to Stimulus Studio will be documented in this file.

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
