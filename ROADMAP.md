# Development Roadmap

Stimulus Studio is being built iteratively in public toward reproducible, researcher-controlled 3D stimulus pipelines. Milestones below distinguish currently implemented software from planned future work.

## Milestone status

| Order | Milestone | Status | Verification target |
| --- | --- | --- | --- |
| 1 | Standalone portable glTF 2.0 inspection & export (`portable.py`) | Implemented (`v0.1.0`) | Automated unit and adversarial tests on synthetic GLB fixtures. |
| 2 | Non-visual factorial experiment recipe & dry-run CLI (`experiment.py`) | Implemented (`v0.1.0`) | Automated 2×2×2 factorial expansion, seeded schedules, controlled-difference audits, and zero-based `planned` CSV/JSON/TSV outputs. |
| 3 | Bring-your-own-rig mapping & gait/contact measurement (`rig_map.py`, `motion.py`, `contact.py`) | Implemented (PR #7) | Automated humanoid skin mapping, linear walk QC over three cycles, and deterministic prop targets. |
| 4 | Environment registry, portable packaging, licensing manifests & FPS validation (`v0.2.0`) | Implemented (PR #8) | 17-environment registry, BYOE extension, standalone & shared-library packager/installer, 90-set CC0 SHA-256 manifests, and strict/explicit FPS validation. |
| 5 | Standardised spatial staging, research cameras & clearance checks (`v0.3.0`) | Implemented (PR #9) | Metre-scale markers, standing-volume proxy clearance across all 17 environments (fixing `H02` and `K01`), 4K / 2.0 m camera solver with explicit conflict reporting. |
| 6 | Interactive props, CC0 prop library & isolated condition control (`v0.4.0`) | Implemented (PR #10) | 10 reusable CC0 common props, 35/35 Blender-tested environment prop controls, Kelvin/intensity lighting, JSON condition resolver with variable-isolation auditing, and Release packages. |
| 7 | Mature public release & scholarly publication | Planned | Sustained public development history, community review, independent empirical validation studies, and JOSS submission. |

## Near-term priorities

- **Automated visual regression checks:** Add optional headless Cycles/EEVEE preview diffing for standardized camera viewpoints when Blender is installed.
- **Counterbalancing schedules:** Add optional Latin-square and within-subject counterbalancing helpers alongside seeded block randomization.
- **Additional community BYOE packs:** Document community contribution standards for externally curated CC0 environment archives.
