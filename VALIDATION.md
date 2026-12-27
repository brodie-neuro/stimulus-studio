# Software Verification, Numerical Validation, and Scope Limits

Stimulus Studio separates **software, geometric, and checksum verification** (which is automated and reproducible across machines) from **empirical or perceptual validity** (which depends on human-subject studies and is explicitly **not** claimed by this repository).

## 1. Automated Verification Matrix

| Verification Domain | Module / Script | What Is Checked Numerically / Programmatically | Execution Context |
| --- | --- | --- | --- |
| **Portable glTF 2.0 round-trip** | `portable.py`, `tests/test_portable.py` | Valid glTF 2.0 magic/header/chunk alignment; zero external URIs; finite matrices; rest-pose & animation-channel bone scaling without mutating shared samplers; atomic write + SHA-256 verification; refusal to overwrite existing files. | Pure Python CI (Windows + Linux, Python 3.11 & 3.12) |
| **GLB identifier anonymisation** | `anonymize.py`, `tests/test_consolidation.py` | Zero remaining blocked tokens across scenes/nodes/meshes/materials/images/textures/skins/animations/asset extras; **bit-for-bit identical** binary BIN chunk SHA-256; zero changes to skeletal bones, clips, morphs, or embedded image count. | Pure Python CI + verified on `C1`, `ML1`, `ML2` release archives |
| **Humanoid skeleton role mapping** | `rig_map.py`, `tests/test_motion.py` | Strict canonical joint role resolution across 88 skeletal joints (while safely ignoring accessory skin controls such as `C1`'s 4 scarf bones), hierarchy validation, and animation channel coverage. | Pure Python CI + verified on `C1`, `ML1`, `ML2` |
| **Kinematic walk & contact QC** | `motion.py`, `contact.py`, `tests/test_motion.py` | Pelvis excursion (mm), foot height/ground penetration, stride cycle regularity, and foot-sliding over 3 linear walk cycles at 30 Hz and 60 Hz; deterministic prop-transfer contact frame generation. | Pure Python CI + measured on `C1` (`6.977 mm` @ 30 Hz), `ML1`/`ML2` (`21.169 mm` @ 30 Hz) |
| **Environment manifest, packaging & installation** | `environments/{registry,manifest,packaging,validation,loader}.py`, `tests/test_environments.py` | Canonical `E01`–`E17` ↔ `R01`–`L04` alias consistency; zero duplicate IDs or semantic prop IDs; SHA-256 integrity of every packaged file; zip-slip path traversal rejection; paths with spaces; missing-dependency failure; standalone & shared-library installation. | Pure Python CI + verified on all 17 Release `v0.4.0` archives |
| **Spatial staging & actor clearance** | `environments/placement.py`, `scripts/standardize_environment.py` | Right-handed metre coordinates; 11 named non-rendering markers; multi-point foot-support raycast flatness and standing-volume generic cylinder proxy collision checks (`0` production characters loaded). | Pure Python unit tests + headless Blender 4.5.17 across all 17 environments (`17/17` `clear=True`) |
| **Research camera math & framing** | `environments/cameras.py`, `tests/test_environments.py` | Exact pinhole projection (`4×4` world pose, `3×3` intrinsics, vertical FOV, sensor fit), constant projected actor height across environments, `2.0 m` close-detail preset, `3840×2160` production & `1440×810` preview modes, explicit `CameraConstraintConflict` on over-constrained requests. | Pure Python CI + headless Blender 4.5.17 |
| **Interactive props & variable isolation** | `environments/{props,lighting,conditions}.py`, `scripts/apply_condition.py` | Strict `controls_tested` gating (untested props cannot claim physical interactivity); hinge/slide range clamping; Kelvin blackbody conversion; deterministic `condition_sha256`; `audit_variable_isolation()` asserting unchanged parameters remain identical; explicit `departures` logging. | Pure Python CI + `35/35` environment-native controls verified in headless Blender 4.5.17 |
| **Factorial design & FPS consistency** | `experiment.py`, `tests/test_experiment.py` | Full Cartesian condition crossing, repeatable seeded randomization, single-factor matched-pair generation, explicit recipe-vs-environment FPS checks (`strict` vs `explicit_override`), strict `timing_basis = "planned"` separation (never labelled `measured`). | Pure Python CI |
| **Schema, Studio HTTP & privacy leak checks** | `schemas/*.schema.json`, `studio/server.py`, `tests/test_consolidation.py` | JSON Schema validation of all shipped manifests (`character_manifest.json`, `environment_manifest.json`, `clip_inventory.json`, `prop_library.json`, `ASSET_MANIFEST.json`); loopback-only HTTP + `403` cross-origin rejection on portable Studio endpoints; automated repository scan blocking personal character names and hardcoded local paths. | Pure Python CI |

## 2. Empirical Real-Defect Catches During Verification

Automated checks caught genuine geometric and data defects before public release:

1. **Missing CC0 normal/roughness maps (`island_tree_01`):** Detected by automated dependency auditing across all 17 blends; resolved by fetching the verified Poly Haven CC0 EXR maps (`0` missing dependencies remaining).
2. **Non-procedural canvas image (`E16` / `L03`):** Identified during provenance inspection and replaced with an original Apache-2.0 procedural canvas (`generate_lift_graphics.py`).
3. **Rug-edge height discontinuity in `E06` (`K01` Montessori Playroom):** Independent foot-support raycasts at candidate `(0.0, -0.5, 0.013)` detected a `33 mm` foot height spread across the rug seam; spawn was refined to `(0.0, -0.45, 0.013)` (`0.000 m` spread, `0` collisions).
4. **Conveyor parcel slide axis sign in `E02` (`R02` Automated Logistics Bay):** Headless Blender prop-control verification caught a negative slide clamp; corrected to verified `[0.0, 1.2] m`.
5. **Packed texture bloat in `E14`–`E17` (`L01`–`L04`):** Relinking packed maps to `//assets/...` reduced combined `.blend` sizes from `1,029.66 MB` to `13.81 MB` (`98.7%` reduction) with zero visual loss.
6. **Stale OS temporary-directory image paths in `E06`–`E08` (`K01`–`K03`):** Detected and sanitized (15 stale image paths cleaned).

## 3. Clean-Clone Installation Verification

Every release is verified by cloning `https://github.com/brodie-neuro/stimulus-studio.git` into an isolated temporary directory outside the development workspace (including paths containing spaces), installing in a clean Python virtual environment, running the full `pytest` suite and `examples/run_self_contained_example.py`, downloading published `.zip` + `.sha256` assets from GitHub Releases, verifying SHA-256 digests, installing and validating an environment offline, and running `map-rig --strict` and `motion-qc` on an extracted character GLB.

## 4. Explicit Scientific & Technical Limitations

- **No empirical perceptual validation claimed:** Automated geometric, kinematic, and checksum checks verify internal software correctness only. They do **not** establish perceived realism, social presence, ecological validity, or equivalence across human vs. robotic agents.
- **Planned vs. measured timing:** `dry-run` outputs record **planned** event frames and timestamps only. Any timing derived from rendered video frames, display photometers, or behavioral response logs must be recorded separately as `measured`.
- **Animation inventory scope:** The 22 embedded clips in `C1`, `ML1`, and `ML2` are the current embedded animation inventory — not a complete biomechanical movement system or 22 independently validated behaviours.
- **Rendering fidelity & confounds:** Switching environments changes indirect light bounce, specular reflections, background clutter, and spatial frequency spectra even when camera distance, focal length, and key-light Kelvin are held constant. See [`docs/reproducibility_and_rationale.md`](docs/reproducibility_and_rationale.md) and [`docs/limitations.md`](docs/limitations.md) for full methodological guidance.
