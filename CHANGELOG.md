# Changelog

All notable changes to Stimulus Studio will be documented in this file.

## [0.1.0-dev] - Unreleased

### Added
- Initial public software-only repository structure with Apache-2.0 licence, contribution guide, provenance and AI assistance disclosure, roadmap, limitations documentation, and GitHub Actions CI.
- `stimulus_studio.portable`: strict glTF 2.0 (`.glb`) loader, structural inventory inspector, non-mutating shared-sampler transform baker, PBR material and embedded PNG texture updater, and atomic non-clobbering exporter with SHA-256 verification.
- `stimulus_studio.experiment`: non-visual 2×2×2 factorial experiment recipe builder (`C1`/`C2` × `E1`/`E2` × `apple`/`orange`), controlled-difference matcher, seeded presentation scheduler, missing-asset checker, and deterministic `recipe.json` / `trials.csv` / `planned_events.tsv` writer using zero-based frames and seconds (`timing_basis = planned`).
- `stimulus_studio.cli`: unified `stimulus-studio` command-line interface (`inspect`, `export`, `dry-run`).
- `scripts/place_in_blender.py`: optional standalone Blender 4.5 placement helper.
- Comprehensive `pytest` suite using synthetic in-memory glTF 2.0 fixtures only.
