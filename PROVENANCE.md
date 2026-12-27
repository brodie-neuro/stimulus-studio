# Provenance, Licensing, and AI Assistance Disclosure

## Software licence and provenance

- All original Python source files, tests, CI workflows, environment-standardization scripts, metadata schemas, procedural graphics, and documentation in this repository are original code authored for the Stimulus Studio project and distributed under the **Apache License, Version 2.0** (`LICENSE`).
- The core package (`stimulus_studio`, including `stimulus_studio.environments`) depends solely on the Python 3.11+ standard library. Optional development testing uses `pytest`.
- Optional Blender helper scripts (`scripts/place_in_blender.py`, `scripts/standardize_environment.py`, `scripts/apply_condition.py`) target the standard `bpy` Python API bundled with Blender 4.5 LTS.

## Third-party environment assets and licence separation

- Large `.blend` scenes, PBR texture maps, HDRIs, and photogrammetry models are **excluded from Git history** and distributed separately as independently verifiable archives on GitHub Releases.
- All third-party textures (50 sets), HDRIs (13), and 3D photogrammetry models (27) referenced by the 17 standalone Stimulus Studio environments are sourced from **Poly Haven** under the **Creative Commons Zero v1.0 Universal (CC0-1.0)** Public Domain Dedication.
- Third-party assets **retain their original CC0-1.0 licence** and are **never** relicensed under Apache-2.0. Complete per-file SHA-256 checksums, sizes, authors, source URLs, and per-environment dependency mappings are recorded in [`ASSET_MANIFEST.json`](ASSET_MANIFEST.json), [`ASSET_MANIFEST.csv`](ASSET_MANIFEST.csv), [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md), and [`docs/environment_licenses.md`](docs/environment_licenses.md).
- All 17 standalone environments are strictly **character-free and robot-free** (`0` armatures). Researchers supplying their own characters (`C1`, `C2`, etc.) remain solely responsible for verifying upstream character licences and likeness rights.

## Generative AI assistance disclosure

In accordance with transparent research software practice and current Journal of Open Source Software (JOSS) generative-AI guidance:

- Generative AI coding assistants were used during development of this repository to help draft, refactor, harden, document, and write automated tests for software modules (`portable.py`, `experiment.py`, `cli.py`, `environments/*`, `rig_map.py`, `motion.py`, `contact.py`, Blender helper scripts, CI configuration, and documentation), as well as to assist in authoring procedural Python environment-generation scripts.
- All code, provenance manifests, spatial clearance checks, prop control tests, security boundaries, and documentation were verified programmatically via automated test suites (`pytest` across Windows and Linux CI runners, headless Blender 4.5.17 validation, live Poly Haven API licence queries, and clean-machine archive installation checks) and curated under maintainer responsibility before publication.
- One earlier non-procedural AI-generated canvas image in `L03` (`art_kensington_landscape.png`) was explicitly identified during provenance auditing and replaced with a verified pure-Python procedural landscape (`Lift_HyperReal/generate_lift_graphics.py`) prior to release.
- No fabricated commit history, synthetic adoption claims, or unverified empirical validation claims are included in this repository.
- Contributors submitting pull requests who use generative AI tools are asked to disclose that assistance clearly in the pull request description and verify all submitted code and tests.
