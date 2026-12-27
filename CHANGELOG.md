# Changelog

All notable changes to Stimulus Studio will be documented in this file.

## [0.4.0] - 2026-12-27

### Added
- `stimulus_studio.environments.props`: reusable CC0 1.0 procedural common prop catalog (`apple`, `orange`, `mug`, `glass`, `book`, `ball`, `key`, `screwdriver`, `box`, `bottle`), environment-native prop descriptors with constrained hinge/slide math, and strict `controls_tested` gating.
- `stimulus_studio.environments.lighting`: blackbody Kelvin-to-RGB conversion, time-of-day presets, intensity scaling, and isolated lighting resolution.
- `stimulus_studio.environments.conditions`: reproducible JSON experimental condition resolver, explicit `departures` log, deterministic `condition_sha256`, and `audit_variable_isolation()`.
- `scripts/apply_condition.py`: headless Blender 4.5+ condition applier and prop/door control verifier.
- CLI subcommands `stimulus-studio environments props` and `stimulus-studio environments resolve-condition`.
- Complete JOSS documentation suite (`docs/environments_catalogue.md`, `docs/installation_guide.md`, `docs/environments_api.md`, `docs/byoe_and_tutorials.md`, `docs/reproducibility_and_rationale.md`) and example condition JSONs under `examples/`.
- Independently downloadable, SHA-256-verified standalone environment packages published as GitHub Release assets.

### Fixed
- Refined `K01` (`Montessori Playroom`) `ACTOR_SPAWN_01` from candidate `(0.0, -0.5, 0.013)` (where foot-area raycasts detected a 33 mm rug-edge seam spread) to verified flat rug center `(0.0, -0.45, 0.013)` (`0.000 m` spread, 0 collisions).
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
