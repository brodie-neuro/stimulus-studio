# Scientific Software Publication Readiness (SoftwareX & JOSS)

This document provides an honest, itemised readiness assessment for submitting **Stimulus Studio** to **SoftwareX** (primary target) while retaining the **Journal of Open Source Software (JOSS)** as an alternative publication route.

Status legend:
- **Implemented:** Verified in the public repository and CI.
- **Partially Implemented:** Core foundation exists publicly; additional engineering or metadata is still required before submission.
- **Planned:** Documented on the roadmap; not yet implemented or claimed.

## 1. SoftwareX Readiness Checklist (Primary Target)

| SoftwareX Criterion | Status | Evidence / Remaining Action |
| --- | --- | --- |
| **OSI-approved open-source licence & clear third-party separation** | **Implemented** | Apache-2.0 (`LICENSE`), `NOTICE`, `THIRD_PARTY_NOTICES.md`, `ASSET_LICENSES.md`, `ASSET_MANIFEST.json`/`.csv`; CC0-1.0, MIT, and CMU assets never relicensed as Apache-2.0. |
| **Self-contained, clean-clone installable codebase** | **Implemented** | Pure Python 3.11+ standard-library core (`pyproject.toml`), zero hardcoded personal/machine paths, Windows + Linux CI matrix, clean-clone verification outside dev workspace. |
| **Modular research software architecture** | **Implemented** | Modular `src/stimulus_studio/` (GLB export, anonymiser, character registry, 17-env registry/packaging/placement/cameras/props/lighting/conditions, factorial experiment planner, rig mapping & gait/contact QC) + portable `studio/` loopback UI + headless Blender `scripts/`. |
| **Reproducible illustrative example runnable by reviewers without large downloads** | **Implemented** | `python examples/run_self_contained_example.py` executes in `< 5 s` offline with synthetic fixtures. |
| **Machine-readable schemas & metadata** | **Implemented** | 5 JSON Schema Draft 2020-12 files in `schemas/` validated against repository manifests in CI. |
| **Automated verification & numerical QC** | **Implemented** | `pytest` suite across Windows & Linux (Python 3.11 & 3.12), strict `rig_map` + 30/60 Hz `motion-qc`, 17/17 Blender 4.5.17 clearance & 35/35 prop control checks, variable-isolation audits, SHA-256 archive verification. |
| **Genuine, transparent development history** | **Implemented** | Public commits, issues, milestones (`v0.2.0`–`v0.4.0`), and reviewed PRs (#7–#12) with zero fabricated history or synthetic adoption claims. |
| **Original Software Publication (OSP) manuscript & metadata table** | **Partially Implemented** | Draft manuscript starter exists at `paper/paper.md` and `paper/paper.bib`; must be expanded into SoftwareX's structured sections (*Motivation and significance*, *Software description*, *Illustrative examples*, *Impact*, *Conclusions*) plus mandatory SoftwareX Code Metadata Table. |
| **Archival DOI & author/affiliation metadata** | **Partially Implemented** | `CITATION.cff`, `pyproject.toml`, and `paper/paper.md` list **Brodie Mangan** (`ORCID: 0009-0002-8466-5423`, **Memory Lab, Hebrew University of Jerusalem**); remaining item is minting a Zenodo archival DOI for the submission release tag. |
| **Portable Studio UI & multi-trial batch orchestration** | **Implemented (Core)** | `stimulus-studio fetch` (selective SHA-256 downloader), `stimulus-studio batch` (resumable headless stage-only orchestrator, remote GPU `render_batch.sh`/`.ps1`, and `measured_events.tsv` validation), and upgraded `studio/` UI (installed asset status, preview PNGs, visual condition diff, batch planner) are implemented with zero local rendering; live browser WebGL 3D viewport remains **Planned**. |
| **External empirical case study / independent lab usage** | **Planned** | Not yet performed and explicitly **not claimed**. A pilot cognitive/behavioural study or documented external reproduction run will strengthen the SoftwareX *Impact* section prior to journal submission. |

## 2. JOSS Alternative Route Checklist

| JOSS Criterion | Status | Evidence / Remaining Action |
| --- | --- | --- |
| **Public repository with OSI licence & clear installation instructions** | **Implemented** | `LICENSE`, `INSTALLATION.md`, `RESEARCHER_QUICKSTART.md`. |
| **Automated tests & CI passing on fresh installs** | **Implemented** | `.github/workflows/ci.yml` on `ubuntu-latest` & `windows-latest` × Python `3.11` & `3.12`. |
| **Community guidelines & contributing docs** | **Implemented** | `CONTRIBUTING.md`, GitHub Issues/PR workflow. |
| **Statement of need & scholarly paper (`paper/paper.md`, `paper/paper.bib`)** | **Partially Implemented** | Initial draft present; requires full peer-reviewed literature comparison (e.g. PsychoPy, BlenderProc, Kubric, ThreeDWorld, Rocketbox/MoveBox, GNM) and ORCID/affiliation metadata. |
| **Generative AI disclosure compliant with JOSS policy** | **Implemented** | Documented transparently in `PROVENANCE.md`. |
| **Sustained multi-month development history & clear research scope** | **Partially Implemented** | Substantial engineering milestones completed; continuing iterative releases with Codex's ongoing biomechanics/character integration and external user feedback will further strengthen review readiness. |

## 3. Capability Implementation Matrix (Strict Honesty Ledger)

| Capability | Current Status | Details |
| --- | --- | --- |
| Bring Your Own Environment (BYOE) registry, standardization, packaging & validation | **Implemented** | Custom `--registry`, `standardize_environment.py`, standalone/shared `.zip` + SHA-256 packaging & install. |
| 17 Standalone editable Blender environments (`E01`–`E17`) | **Implemented** | All 17 published on Release `v0.4.0`, verified clear (`17/17`), 0 missing textures, 35/35 tested prop controls. |
| Bring Your Own Character (BYOC) GLB inspection, portable export & anonymisation | **Implemented** | `inspect`, `export`, `anonymize-glb` with binary-preserving verification. |
| Skeleton role mapping (`map-rig`) & linear walk/contact QC (`motion-qc`) | **Implemented** | Codex PR #7 preserved verbatim; strict 88-joint mapping + accessory bone support + 30/60 Hz metrics. |
| Cleared neutral character release packs (`C1`, `ML1`, `ML2`) | **Implemented** | Anonymised & verified (`0` personal leaks) for Release `v0.5.0`; `C2`–`C6` & child rigs excluded pending clearance. |
| Declarative environment conditions, camera solver & variable-isolation audit | **Implemented** | `resolve-condition`, `apply_condition.py`, 10 CC0 common props, Kelvin lighting, explicit `departures` log. |
| Non-visual factorial experiment planning & explicit FPS validation | **Implemented** | `dry-run` producing `recipe.json`, `trials.csv`, `planned_events.tsv` (`timing_basis = "planned"`). |
| Portable localhost Studio UI (`studio/`) | **Implemented (Core)** | Asset library status, preview PNG gallery, side-by-side visual condition diff, and remote batch planner implemented in pure Python/JS; live WebGL 3D preview remains **Planned**. |
| One-command selective release fetcher (`fetch`) | **Implemented** | Downloads & SHA-256-verifies individual `E01`–`E17` environments and `C1`/`ML1`/`ML2` characters with offline `--source-dir` mirror support. |
| Multi-trial batch orchestration & measured timing logs (`batch`) | **Implemented** | Resumable `batch_manifest.json`, headless stage-only `.blend` assembly, remote GPU `render_batch.sh`/`.ps1` scripts (never renders locally), and strict `measured_events.tsv` validation. |
| Interactive physical object-grasp composition | **Partially Implemented** | Deterministic prop-transfer contact frame calculation (`contact.py`) and environment prop anchors exist; full kinematic reach-and-grasp solver remains **Planned**. |

## 4. Recommended Pre-Submission Actions for Maintainers

1. Complete the SoftwareX Code Metadata Table and expand the literature comparison in `paper/paper.md` / `paper/paper.bib` (author **Brodie Mangan**, ORCID `0009-0002-8466-5423`, and **Memory Lab, Hebrew University of Jerusalem** affiliation are already populated).
2. Complete the SoftwareX Code Metadata Table and expand the literature comparison in `paper/paper.md` / `paper/paper.bib`.
3. Mint a Zenodo archival release DOI mirroring the submission tag (and optionally mirror the `v0.4.0`/`v0.5.0` release assets for permanent archival).
4. Have one independent colleague (outside the development machine) run `INSTALLATION.md` and `RESEARCHER_QUICKSTART.md` on a fresh Linux or macOS machine and log any usability feedback as GitHub Issues.
5. Keep `brodie-neuro/memory-lab-stimuli` private until the project owner explicitly approves archiving or retiring it after reviewing `REPOSITORY_CONSOLIDATION.md`.
