# Experiments Directory

Contains neutral, anonymised factorial experiment condition templates migrated and updated from earlier development prototypes.

- [`example_factorial_conditions.csv`](example_factorial_conditions.csv) — Neutral 2×2×2 factorial plan (`C1` / `ML1` × `E13` Architectural Gallery / `E12` Astronomical Observatory × `apple` / `orange`) aligned to native `24 FPS` with explicit `timing_basis = planned`.
- Generate full deterministic `recipe.json`, `trials.csv`, and `planned_events.tsv` schedules via:

```bash
stimulus-studio dry-run --actors C1,ML1 --environments E12,E13 --props apple,orange --fps 24 --seed 42 --output ./out_dry_run
```
