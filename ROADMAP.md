# Development Roadmap

Stimulus Studio is being built iteratively in public toward reproducible, researcher-controlled 3D stimulus pipelines. Milestones below distinguish currently implemented software from planned future work.

## Milestone status

| Order | Milestone | Status | Verification target |
| --- | --- | --- | --- |
| 1 | Standalone portable glTF 2.0 inspection & export (`portable.py`) | Implemented (`0.1.0-dev`) | Automated unit and adversarial tests on synthetic GLB fixtures (malformed inputs, shared samplers, embedded PNG maps, atomic writes, deterministic hashes). |
| 2 | Non-visual factorial experiment recipe & dry-run CLI (`experiment.py`) | Implemented (`0.1.0-dev`) | Automated tests covering 2×2×2 factorial expansion (`C1`/`C2` × `E1`/`E2` × `apple`/`orange`), repeatable seeded schedules, controlled-difference audits, missing-asset reports, and zero-based `planned` CSV/JSON/TSV outputs. |
| 3 | Bring-your-own-asset import contracts | Planned | Skeleton mapping, unit/up-axis checks, explicit reporting of unsupported bones, textures, or channels without silent fallbacks. |
| 4 | Geometry-verified action and contact measurement | Planned | Measure actual onset, first contact, lift, release, end, foot drift, and penetration from evaluated geometry and store them distinctly from planned timings. |
| 5 | Guided authoring workflow & scene recipes | Planned | Expose actor, environment, prop, action, camera, and lighting recipes through both CLI and interactive tooling sharing one schema. |
| 6 | Mature public release & scholarly publication | Planned | Sustained public development history, clean-machine reproduction, documented genuine research usage, and JOSS submission readiness. |

## Near-term priorities

- **Rig import validation:** Expand landmark mapping to accept user-supplied bone-name dictionaries rather than assuming fixed joint names.
- **Measured vs. planned event separation:** Add an optional post-evaluation validator that computes contact frames from evaluated 3D geometry and compares them against `planned_events.tsv` without overwriting planned targets.
- **Counterbalancing schedules:** Add optional Latin-square and within-subject counterbalancing helpers alongside seeded block randomization.
- **Clean-machine verification:** Maintain cross-platform CI (`ubuntu-latest` and `windows-latest`, Python 3.11 and 3.12) across every commit and pull request.
