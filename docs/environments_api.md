# Environments Technical API & CLI Reference

All modules under `stimulus_studio.environments` depend solely on the Python 3.11+ standard library and operate offline without requiring Blender for metadata, packaging, validation, camera solving, or condition resolution.

## Module Map

| Module | Responsibilities |
| --- | --- |
| `stimulus_studio.environments.registry` | Canonical 17-environment registry (`default_registry()`), `EnvironmentRegistry`, BYOE custom JSON loading (`load_custom_file()`), ID & duplicate-ID validation. |
| `stimulus_studio.environments.loader` | Cross-platform `pathlib` relative path normalization (`normalize_rel_posix()`), traversal/personal-path rejection, space-safe resolution (`safe_resolve_under()`), shared vs. standalone dependency lookup, Blender auto-detection (`detect_blender()`). |
| `stimulus_studio.environments.manifest` | Streaming SHA-256 hashing (`sha256_file()`), `checksums.sha256` generation & verification, `ASSET_MANIFEST.json` validation (enforcing third-party licence separation), and CSV export (`render_asset_manifest_csv()`). |
| `stimulus_studio.environments.validation` | Dynamic package validation (`validate_environment_package()`, `validate_all_packages()`), duplicate semantic ID detection, character-free enforcement, and explicit frame-rate checking (`check_fps_consistency()`). |
| `stimulus_studio.environments.packaging` | Standalone (`assets/` bundled) and shared-library packaging (`package_environment()`), zip-slip-safe archive installation (`install_environment()`). |
| `stimulus_studio.environments.placement` | Right-handed metre conventions (`+X` right, `+Y` forward, `+Z` up, floor `Z=0.000 m`), 11 standard non-rendering markers, floor-contact checks (`check_floor_contact()`), and standing-cylinder proxy clearance (`evaluate_spawn_clearance()`). |
| `stimulus_studio.environments.cameras` | Standardized research camera rig (`CAMERA_STANDARD`, `CAMERA_WIDE`, `CAMERA_MEDIUM`, `CAMERA_CLOSE` at `2.0 m`, production `3840×2160`, preview `1440×810`), exact 4×4 world & 3×3 intrinsics matrices, projected actor height math, and explicit `CameraConstraintConflict` reporting. |
| `stimulus_studio.environments.props` | Reusable CC0 procedural common prop catalog (`apple`, `orange`, `mug`, `glass`, `book`, `ball`, `key`, `screwdriver`, `box`, `bottle`), environment-native prop descriptors, constrained hinge/slide math (`compute_constraint_offset()`), and `controls_tested` gating. |
| `stimulus_studio.environments.lighting` | Blackbody `kelvin_to_rgb()` (`1800–12000 K`), time-of-day presets, intensity scaling, and isolated lighting resolution (`resolve_lighting_condition()`). |
| `stimulus_studio.environments.conditions` | Declarative JSON condition resolver (`resolve_condition()`, `load_and_resolve_condition()`), explicit `departures` log, deterministic `condition_sha256`, and variable-isolation auditing (`audit_variable_isolation()`). |

## CLI Reference

```bash
# List all 17 environments (optional filters: --suite, --category, --registry)
stimulus-studio environments list --suite expanded_8

# Inspect metadata for a registry ID or installed package
stimulus-studio environments inspect H01

# Validate checksums, dependencies, semantic IDs, and FPS consistency
stimulus-studio environments validate H01 --env-root ./envs --recipe-fps 24
stimulus-studio environments validate-all --env-root ./envs

# Package an environment (standalone or --shared-library, optional --archive)
stimulus-studio environments package H01 --source-blend H01.blend --asset-root ./pbr_cc0 --output ./dist --archive

# Install a packaged environment directory or .zip into a clean destination
stimulus-studio environments install stimulus-studio-env-H01-v0.4.0.zip --dest ./envs

# List reusable CC0 common props and environment-native props
stimulus-studio environments props --env-id L01

# Validate and resolve an experimental condition JSON offline
stimulus-studio environments resolve-condition examples/condition_h01_orange.json --output resolved.json
```

## Headless Blender 4.5+ Helper Scripts

1. **`scripts/standardize_environment.py`** — Adds non-rendering `STAGING_MARKERS` and `RESEARCH_CAMERAS` collections to any `.blend` without modifying artistic cameras or characters, validates `ACTOR_SPAWN_01` standing clearance, sanitizes packed temp paths, relinks packed CC0 maps, and records performance benchmarks.
2. **`scripts/apply_condition.py`** — Opens a packaged `environment.blend` read-only, spawns/substitutes procedural CC0 props at named anchors, applies lighting, material overrides, and constrained door transforms, tests moved controls, optionally inserts a generic cylinder proxy (never production characters), and writes a fresh `.blend` + execution report JSON.
3. **`scripts/place_in_blender.py`** — Imports a researcher-supplied portable `.glb` actor at a chosen spawn coordinate and isolates a named NLA clip.
