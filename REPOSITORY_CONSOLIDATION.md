# Repository Consolidation Record

This document records the structured consolidation of Stimulus Studio into one authoritative, public, publication-ready research software repository (`https://github.com/brodie-neuro/stimulus-studio`).

## 1. Authoritative Destination vs. Legacy Private Repository

| Repository | Visibility | Role | Status |
| --- | --- | --- | --- |
| `https://github.com/brodie-neuro/stimulus-studio` | **Public** | Authoritative research software repository, schemas, tests, CI, documentation, and modular verified GitHub Release asset packs. | **Active & authoritative (`v0.5.0`)** |
| `https://github.com/brodie-neuro/memory-lab-stimuli` | **Private** | Early private development preview (`v0.1.0-alpha.1`, 10 tracked files, 17 unverified preview release assets). | **Kept strictly private & untouched** pending owner sign-off after consolidation review. Raw private Git history was **never** merged into the public repo. |

## 2. Safe Amalgamation Principles Applied

1. **No raw private Git history merge:** Private commits, reference inputs, early draft screenshots, and unverified binaries were never imported into the public Git tree. A recoverable bare mirror of the private repository was archived locally before consolidation.
2. **Preservation of concurrent public work:** All prior public software commits — including portable glTF 2.0 export (`portable.py`), factorial dry-run planning (`experiment.py`), humanoid rig mapping and gait/contact QC (`rig_map.py`, `motion.py`, `contact.py`, `demo_motion.py`, PR #7), and environment standardization (`environments/*`, PRs #8–#11) — were preserved intact alongside all automated tests.
3. **Neutral public identifiers & anonymisation:** All public characters, environments, props, manifests, documentation, examples, and tests use neutral identifiers (`C1`, `C2`, …; `ML1`, `ML2`; `E01`–`E17`). Personal character names, original reference photographs, and local Windows paths were excluded or anonymised.
4. **Separate licensing verification:** Every external dependency (Poly Haven CC0-1.0, Google GNM Apache-2.0 + MIT tongue, Meta MHR Apache-2.0, Microsoft Rocketbox/MoveBox MIT, CMU Mocap notice, 100STYLE CC-BY-4.0) was audited individually rather than assumed to fall under Apache-2.0.

## 3. Component Reconciliation Summary

| Component | Source | Disposition in `stimulus-studio` | Notes |
| --- | --- | --- | --- |
| Portable GLB inspection/export (`portable.py`) | Public `main` | **Authoritative (`src/stimulus_studio/portable.py`)** | Pure Python 3.11+ stdlib; hardened atomic export. |
| Humanoid rig mapping & motion QC (`rig_map.py`, `motion.py`, `contact.py`, `demo_motion.py`) | Public PR #7 | **Preserved verbatim (`src/stimulus_studio/`)** | 10 automated motion/rig tests intact; `map-rig` & `motion-qc` CLIs intact. |
| GLB identifier anonymiser (`anonymize.py`) | Consolidated (`v0.5.0`) | **Added (`src/stimulus_studio/anonymize.py`)** | Renames embedded glTF JSON names to neutral IDs while preserving the binary BIN chunk bit-for-bit and keeping all mapped skeletal bones untouched. |
| Neutral character & clip catalog (`characters.py`, `characters/`, `motions/`) | Reconciled from local & private specs | **Added (`v0.5.0`)** | 88 shared mapped joints (+4 scarf accessory controls on `C1`), 22-clip current animation inventory (not claimed as validated behaviours). |
| Environment suite (`E01`–`E17` / `R01`–`L04`) | Local builders + Public PRs #8–#11 | **Authoritative (`src/stimulus_studio/environments/` + Release `v0.4.0`)** | Replaces early `v0.1.0-alpha.1` packed preview blends (which had missing `island_tree_01` maps and >1 GB texture bloat) with 17 verified standalone `.zip` archives (`0` missing deps, `0` armatures). |
| Blender placement & condition helpers (`place.py` → `scripts/`) | Private `place.py` + Public PRs | **Consolidated (`scripts/place_in_blender.py`, `standardize_environment.py`, `apply_condition.py`)** | Hardened CLI parsing, finite coordinate checks, zero hardcoded paths. |
| Factorial experiment templates (`conditions.csv`) | Private `conditions.csv` | **Migrated & anonymised (`experiments/example_factorial_conditions.csv`)** | Updated to neutral IDs (`C1`, `ML1`, `E12`, `E13`), native `24 FPS`, and explicit `timing_basis = planned`. |
| Upstream notices (`notices/*`) | Private `notices/` + local `FidelityLab/` | **Consolidated (`NOTICE`, `THIRD_PARTY_NOTICES.md`, `ASSET_LICENSES.md`, `ASSET_MANIFEST.json`/`.csv`)** | Added full Google GNM, Meta MHR, Microsoft Rocketbox, CMU Mocap, and 90-set Poly Haven CC0 notices. |
| Portable researcher Studio web interface | Re-engineered from local desktop Studio | **Added (`studio/`)** | Pure Python stdlib loopback server + HTML/JS UI; zero local Windows/browser-profile/private-character dependencies. |
| Machine-readable JSON schemas, benchmarks & paper draft | New consolidation structure | **Added (`schemas/`, `benchmarks/`, `paper/`)** | Draft 2020-12 schemas, Blender 4.5.17 measured benchmarks, SoftwareX/JOSS manuscript workspace. |

## 4. Explicitly Excluded Components (Kept Local / Private)

| Excluded Item | Reason |
| --- | --- |
| Local characters `C2`–`C6` & child development characters | Derived from portrait/generative texture pipelines without separate third-party redistribution clearance; child characters also remain untouched pending ethical/licensing review. |
| Original reference photographs & private image-generation inputs | Personal/private source material; preserved untouched locally and never published. |
| `ML1-ML2-concept.png` (private repo) | OpenAI-generated concept artwork superseded by actual procedural Series 3 3D robot shells. |
| Local speech WAVs (Microsoft Edge Neural TTS) & unverified local audio | Service terms do not grant public CC0 redistribution. |
| Local `FidelityLab/` experiments (`Humanoit` / `Unreal` / `SAFE-Hair` / `NeDO` GPL) | Mixed or restricted non-commercial/publisher licences; local R&D only. |
| Desktop Windows Studio `.exe` launcher, browser profile cache, & raw Blender workspace logs | Machine-specific binaries and caches unsuitable for cross-platform open-source distribution. |
