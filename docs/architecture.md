# Architecture Overview

Stimulus Studio separates pure-Python stimulus engineering software from any desktop application, GPU rendering backend, or large binary asset archives.

## Module boundaries

1. **`stimulus_studio.environments`** (Python 3.11+ stdlib only)
   - `registry.py` — Canonical 17-environment registry and BYOE custom JSON extension with duplicate-ID guards.
   - `loader.py` — Cross-platform relative `pathlib` resolution (supporting paths with spaces), personal/temp-path rejection, shared vs. standalone dependency lookup, and Blender auto-detection.
   - `manifest.py` — Streaming SHA-256 hashing, `checksums.sha256` verification, and `ASSET_MANIFEST.json`/`.csv` validation enforcing Apache-2.0 vs. CC0-1.0 licence separation.
   - `validation.py` — Dynamic package validation, semantic ID uniqueness checks, character-free verification (`armature_count == 0`), and explicit FPS consistency checking.
   - `packaging.py` — Standalone and shared-asset-library environment packaging and zip-slip-safe archive installation.
   - `placement.py` — Metre-scale coordinate conventions, 11 non-rendering markers, floor-contact checks, and generic cylinder proxy standing-volume clearance evaluation.
   - `cameras.py` — Standardized experimental camera solver (`CAMERA_STANDARD`, `CAMERA_WIDE`, `CAMERA_MEDIUM`, `CAMERA_CLOSE` at `2.0 m`, `3840×2160` / `1440×810`), 4×4 world & 3×3 intrinsics matrices, and explicit `CameraConstraintConflict` reporting.
   - `props.py`, `lighting.py`, `conditions.py` — Reusable CC0 procedural common prop catalog, tested environment-native prop constraints, blackbody Kelvin lighting, declarative JSON condition resolution with explicit `departures`, and `audit_variable_isolation()`.

2. **`stimulus_studio.portable`** (Python 3.11+ stdlib only)
   - Reads and writes self-contained binary glTF 2.0 (`.glb`) containers without requiring Blender, cloning shared animation samplers and writing atomically.

3. **`stimulus_studio.experiment`** (Python 3.11+ stdlib only)
   - Expands factorial stimulus designs while enforcing explicit recipe-vs-environment FPS consistency, single-factor matched-pair audits, deterministic seeded schedules, and strictly `planned` CSV/JSON/TSV outputs.

4. **`stimulus_studio.rig_map`, `motion`, `contact`** (Python 3.11+ stdlib only)
   - Maps humanoid glTF skins to canonical joints, evaluates multi-cycle linear gait tracks, and generates deterministic prop targets.

5. **`stimulus_studio.cli`**
   - Unified `stimulus-studio` CLI exposing `inspect`, `export`, `dry-run`, `environments`, `map-rig`, and `motion-qc`.

6. **Optional headless Blender 4.5+ helpers (`scripts/`)**
   - `standardize_environment.py`, `apply_condition.py`, and `place_in_blender.py` run under `--background --factory-startup --disable-autoexec` to inspect, standardize, manipulate, and stage `.blend` environments without mutating original source files.
