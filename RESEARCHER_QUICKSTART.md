# Researcher Quickstart

This guide takes an independent researcher from a fresh clone to running a zero-download verification workflow, installing one modular environment and one cleared character, resolving a reproducible experimental condition, and inspecting everything in the portable localhost Studio UI.

## 1. Zero-Download Software Verification (Under 15 Seconds)

Requires **Python 3.11+** only (no Blender, no GPU, and no large asset downloads):

```bash
git clone https://github.com/brodie-neuro/stimulus-studio.git
cd stimulus-studio
python -m pip install -e ".[dev]"
python examples/run_self_contained_example.py
```

What this verifies end-to-end on synthetic in-memory fixtures:
1. Strict humanoid skeleton role mapping (`stimulus_studio.rig_map`) and 30 Hz gait/contact QC (`motion`, `contact`).
2. Binary-preserving glTF 2.0 identifier anonymisation (`stimulus_studio.anonymize.anonymize_glb`).
3. Canonical `E01`–`E17` environment lookup, constant-projected-height research camera solving, and prop-swap variable-isolation auditing (`stimulus_studio.environments`).
4. Deterministic 2×2×2 factorial experiment dry run writing `recipe.json`, `trials.csv`, and zero-based `planned_events.tsv` (explicitly marked `timing_basis: "planned"`).

Run the full automated test suite:

```bash
pytest -v
```

## 2. Inspect Available Characters and Environments

```bash
# List all 17 registered standalone environments (canonical E01-E17 and suite IDs R01-L04)
stimulus-studio environments list

# List only public-release-eligible neutral characters (C1, ML1, ML2) and the 22-clip inventory
stimulus-studio characters list --public-only

# Inspect reusable CC0 common props and environment-native interactive props for E04 (H01)
stimulus-studio environments props --env-id E04
```

## 3. Selective Download for a Single Study

You never need to download the entire asset catalogue (`5.78 GB`). For example, to run a study comparing one robot (`ML1`, `5.06 MB`) and one human character (`C1`, `13.69 MB`) in the Robotics Cleanroom Laboratory (`E01` / `R01`, `90.51 MB`):

1. Download from [GitHub Releases](https://github.com/brodie-neuro/stimulus-studio/releases):
   - Environment (`v0.4.0`): `stimulus-studio-env-R01-v0.4.0.zip` and `.sha256`
   - Characters (`v0.5.0`): `stimulus-studio-char-C1-v0.5.0.zip`, `stimulus-studio-char-ML1-v0.5.0.zip`, and their `.sha256` files
2. Install and checksum-verify the environment into any local directory (spaces in paths are supported):

```bash
stimulus-studio environments install stimulus-studio-env-R01-v0.4.0.zip --dest "./study_assets/environments"
stimulus-studio environments validate E01 --env-root "./study_assets/environments" --recipe-fps 24
```

3. Extract `C1` and `ML1` into `./study_assets/characters/` and run strict rig mapping & gait QC:

```bash
stimulus-studio map-rig ./study_assets/characters/C1/C1.glb --strict
stimulus-studio motion-qc ./study_assets/characters/C1/C1.glb --clip Walk_Cycle --speed 1.07
stimulus-studio map-rig ./study_assets/characters/ML1/ML1.glb --strict
```

## 4. Plan a Reproducible Factorial Condition & Dry Run

Resolve a single declarative environment condition (checking FPS consistency and camera constraint math):

```bash
stimulus-studio environments resolve-condition examples/condition_h01_orange.json --strict-fps --output ./resolved_condition.json
```

Generate a seeded 2×2×2 factorial schedule aligned explicitly with native 24 FPS Blender environments:

```bash
stimulus-studio dry-run \
  --actors C1,ML1 \
  --environments E01,E04 \
  --props apple,orange \
  --fps 24 \
  --seed 42 \
  --output ./study_plan
```

## 5. Apply Condition & Place Actor in Headless Blender 4.5+ (Optional)

When Blender 4.5 LTS is installed locally (see [`INSTALLATION.md`](INSTALLATION.md)):

```bash
# Apply props, lighting, camera preset, and optional cylinder clearance proxy read-only
blender --background ./study_assets/environments/R01/environment.blend \
  --python scripts/apply_condition.py -- \
  --condition ./resolved_condition.json \
  --save-blend ./study_outputs/E01_condition.blend

# Insert an actor GLB cleanly at ACTOR_SPAWN_01 with NLA clip isolation
blender --background ./study_outputs/E01_condition.blend \
  --python scripts/place_in_blender.py -- \
  --actor ./study_assets/characters/ML1/ML1.glb \
  --clip Walk_Cycle \
  --save-blend ./study_outputs/E01_ML1_staged.blend
```

## 6. Explore Interactively in the Portable Localhost Studio UI

```bash
stimulus-studio studio --host 127.0.0.1 --port 8765
```

Then open `http://127.0.0.1:8765` in your browser to browse the 17-environment registry, inspect the neutral character roster and 22-clip inventory, resolve condition JSONs, and generate factorial dry-run plans without touching local paths or external executables.

## Next Steps

- Supply your own character GLB: [`BYOC.md`](BYOC.md)
- Supply your own Blender environment: [`BYOE.md`](BYOE.md)
- Check licensing boundaries before redistributing derived assets: [`ASSET_LICENSES.md`](ASSET_LICENSES.md)
- Inspect automated verification criteria and scientific scope limits: [`VALIDATION.md`](VALIDATION.md)
