# Provenance, Licensing, and AI Assistance Disclosure

## 1. Software Licence and Provenance

- All original Python source files (`src/stimulus_studio/`, `studio/`), automated tests (`tests/`), CI workflows (`.github/`), headless Blender helper scripts (`scripts/`), JSON schemas (`schemas/`), procedural graphics, and documentation in this repository are original code authored for the Stimulus Studio project and distributed under the **Apache License, Version 2.0** (`LICENSE`).
- The core Python package and portable Studio server depend solely on the **Python 3.11+ standard library**. Optional test tooling uses `pytest`.
- Optional headless Blender helper scripts (`scripts/place_in_blender.py`, `scripts/standardize_environment.py`, `scripts/apply_condition.py`) target the standard `bpy` Python API bundled with Blender 4.5 LTS.

## 2. Repository Consolidation & Exclusion Discipline (`v0.5.0`)

- During the `v0.5.0` consolidation, the authoritative public repository (`brodie-neuro/stimulus-studio`) incorporated verified specifications, notices, factorial templates, and neutral manifests without merging raw commit history from the legacy private repository (`brodie-neuro/memory-lab-stimuli`), which remains strictly private.
- All personal character names, local Windows directory paths, original reference photographs, private image-generation inputs, desktop `.exe` launchers, browser caches, and uncleared third-party experimental packages (`FidelityLab/`, speech TTS audio, `C2`–`C6`, and child development characters) were excluded from public distribution.

## 3. Third-Party Assets, Likeness Clearance, and Licence Separation

- **Large binary assets stay outside Git history:** Standalone environment `.zip` archives (`v0.4.0`, 17 environments) and cleared neutral character `.zip` archives (`v0.5.0`, `C1`, `ML1`, `ML2`) are distributed independently via SHA-256-verified GitHub Releases.
- **Environment textures, HDRIs, and models:** All 90 external asset sets (50 PBR texture sets, 13 HDRIs, 27 photogrammetry models; 510 files) referenced by `E01`–`E17` are sourced from **Poly Haven** under **CC0-1.0** and are **never** relicensed under Apache-2.0. Complete SHA-256 digests, file sizes, URLs, and usage records appear in [`ASSET_MANIFEST.json`](ASSET_MANIFEST.json), [`ASSET_MANIFEST.csv`](ASSET_MANIFEST.csv), [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md), and [`ASSET_LICENSES.md`](ASSET_LICENSES.md).
- **Cleared neutral character packs (`C1`, `ML1`, `ML2`):**
  - `C1` contains an anonymised copy of the project owner's explicitly authorised reconstructed 3D likeness built on Google GNM v4 (Apache-2.0 code & weights + Salvador Medina MIT tongue meshes) with procedural dermal/wardrobe shaders and Microsoft Rocketbox (MIT) / CMU Mocap (NSF EIA-0196217) motion notices. Original source photographs remain strictly private and excluded.
  - `ML1` and `ML2` are original procedural Series 3 articulated robotic shells (Apache-2.0, `0` external image files) sharing the 88-joint rig and 22-clip current animation inventory with Microsoft Rocketbox / CMU notices preserved in [`NOTICE`](NOTICE).
- **Zero character contamination in environments:** All 17 standalone environments contain `0` armatures. Researchers using Bring Your Own Character ([`BYOC.md`](BYOC.md)) remain solely responsible for verifying upstream licences and likeness consent for their own models.

## 4. Generative AI Assistance Disclosure (SoftwareX & JOSS)

In accordance with transparent research software practice and current SoftwareX and Journal of Open Source Software (JOSS) generative-AI policies:

- Generative AI coding assistants were used during development of this repository to help draft, refactor, harden, document, and write automated tests for software modules (`portable.py`, `anonymize.py`, `characters.py`, `experiment.py`, `cli.py`, `environments/*`, `rig_map.py`, `motion.py`, `contact.py`, `studio/*`, Blender helper scripts, JSON schemas, CI workflows, and documentation), as well as to assist in authoring procedural Python environment-generation scripts.
- Every software change, provenance manifest, anonymised character archive, spatial clearance audit, interactive prop test, and clean-clone installation was verified programmatically (`pytest` across Windows and Linux CI runners, headless Blender 4.5.17 validation, live Poly Haven API licence queries, binary BIN SHA-256 invariance assertions, and personal-name leak scans) under human maintainer oversight before publication.
- One earlier non-procedural AI-generated canvas image in `E16` (`L03`, `art_kensington_landscape.png`) was identified during provenance auditing and replaced with a verified pure-Python procedural landscape prior to release `v0.4.0`.
- No fabricated commit history, external adoption claims, user studies, or unverified empirical validation outcomes are included in this repository.
- Contributors submitting pull requests who use generative AI tools are asked to disclose that assistance clearly in the pull request description and verify all submitted code and tests.
