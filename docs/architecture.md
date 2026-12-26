# Architecture Overview

Stimulus Studio separates pure-Python stimulus engineering software from any local desktop application, rendering backend, or private asset collection.

## Module boundaries

1. **`stimulus_studio.portable`** (Python 3.11+ stdlib only)
   - Reads and writes self-contained binary glTF 2.0 (`.glb`) containers without requiring Blender.
   - Enforces strict container integrity (header, JSON chunk, BIN chunk, zero external URIs) and structural invariance (bones, morph targets, animation clips, and exact embedded image counts).
   - Clones animation samplers whenever a modified channel shares a sampler with another channel, preventing silent cross-joint corruption.
   - Writes output files via atomic temporary staging so failed operations never overwrite existing outputs or leave partial files.

2. **`stimulus_studio.experiment`** (Python 3.11+ stdlib only)
   - Expands factorial stimulus designs (default: 2 actors × 2 environments × 2 props = 8 conditions) while holding camera, lighting, duration, frame rate, motion clip, and planned event timing strictly constant.
   - Audits every single-factor matched pair (12 pairs in a 2×2×2 cube) to confirm zero uncontrolled differences and attach explicit confound notes.
   - Produces deterministic, seeded trial schedules and machine-readable outputs (`recipe.json`, `trials.csv`, `planned_events.tsv`) without invoking any renderer or motion engine.
   - Performs non-destructive, path-safe asset availability checks (and optional read-only GLB inspection) against a user-supplied asset root, while remaining fully usable with zero assets present.

3. **`stimulus_studio.cli`**
   - Thin command-line entry point (`stimulus-studio`) exposing `inspect`, `export`, and `dry-run` subcommands with JSON summaries on stdout.

4. **`scripts/place_in_blender.py`** (optional Blender 4.5 helper)
   - Standalone script executed inside headless Blender 4.5 (`--background --factory-startup --disable-autoexec`) to import a portable `.glb`, isolate a named NLA clip, apply placement transforms, and save a fresh `.blend` file with condition metadata.
