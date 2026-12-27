# Bring-Your-Own-Environment (BYOE) Workflow & Tutorials

Stimulus Studio is designed so any laboratory can either use the 17 released CC0 environments **or** package and standardize their own custom Blender environments under the exact same validation, staging, camera, and condition contracts.

## 1. Bring-Your-Own-Environment (BYOE) Registration

Create a JSON file describing your custom environment(s), for example `my_lab_registry.json`:

```json
{
  "environments": [
    {
      "env_id": "LAB_KITCHEN_01",
      "slug": "Lab_Kitchen_01",
      "title": "Experimental Home Kitchen",
      "suite": "custom",
      "category": "human",
      "native_fps": 30,
      "primary_spawn_m": [0.0, -0.8, 0.0],
      "floor_elevation_m": 0.0,
      "description": "Custom laboratory kitchen environment built in metres."
    }
  ]
}
```

Inspect it through the standard CLI:

```bash
stimulus-studio environments list --registry my_lab_registry.json --suite custom
stimulus-studio environments inspect LAB_KITCHEN_01 --registry my_lab_registry.json
```

## 2. Environment Creation Tutorial

To make a custom `.blend` scene compatible with Stimulus Studio:

1. **Use metre units and right-handed Z-up axes:** `+X` right, `+Y` forward, `+Z` up, primary structural floor at `Z = 0.000 m`.
2. **Exclude all character and robot armatures:** Keep environments strictly actor-free (`0` armatures) so actor licensing and staging stay cleanly decoupled.
3. **Add non-rendering staging markers:** Add named Empty objects (`hide_render = True`) for `ACTOR_SPAWN_01..03`, `ACTOR_EXIT_01`, `PROP_ANCHOR_01..03`, `INTERACTION_TABLE_01`, `INTERACTION_DOOR_01`, `WALKABLE_AREA`, and `COLLISION_VOLUME` — or run `scripts/standardize_environment.py`.
4. **Use relative asset paths only:** Place third-party textures/HDRIs/models under `assets/{textures,models,hdris}/` and reference them via `//assets/...` with zero absolute or machine-specific paths.
5. **Package and validate:**

```bash
stimulus-studio environments package LAB_KITCHEN_01 \
  --source-blend ./my_kitchen.blend \
  --asset-root ./my_cc0_assets \
  --dependencies-json ./my_deps.json \
  --output ./dist \
  --archive

stimulus-studio environments validate LAB_KITCHEN_01 --env-root ./dist --recipe-fps 30
```

## 3. Prop Manipulation & Experimental Condition Tutorial

The example below places an `orange` at `PROP_ANCHOR_01` in `H01` (`Artisan Coffee Shop and Bakery`) under `5500 K` daylight with a `3840 × 2160` standardized full-body camera at `3.5 m`:

```json
{
  "environment": "H01",
  "seed": 42,
  "camera": {
    "preset": "standard_full_body",
    "resolution": [3840, 2160],
    "distance_m": 3.5
  },
  "lighting": {
    "preset": "standard",
    "temperature_k": 5500
  },
  "props": [
    {
      "id": "target_object",
      "asset": "orange",
      "anchor": "PROP_ANCHOR_01"
    }
  ],
  "fps": 24
}
```

1. **Resolve and validate offline (no Blender required):**

```bash
stimulus-studio environments resolve-condition examples/condition_h01_orange.json --output resolved_h01.json
```

2. **Swap a single experimental variable (`orange` → `apple`) and verify variable isolation in Python:**

```python
from stimulus_studio.environments import audit_variable_isolation, resolve_condition

base = {
    "environment": "H01",
    "seed": 42,
    "fps": 24,
    "camera": {"preset": "standard_full_body", "resolution": [3840, 2160], "distance_m": 3.5},
    "lighting": {"preset": "standard", "temperature_k": 5500},
    "props": [{"id": "target_object", "asset": "orange", "anchor": "PROP_ANCHOR_01"}],
}
swapped = {**base, "props": [{"id": "target_object", "asset": "apple", "anchor": "PROP_ANCHOR_01"}]}

audit = audit_variable_isolation(resolve_condition(base), resolve_condition(swapped), expected_changed={"props"})
assert audit["ok"] is True  # camera, lighting, fps, seed, and door state are strictly preserved
```

3. **Apply the condition to a downloaded standalone `environment.blend` in headless Blender 4.5:**

```bash
blender --background --factory-startup --disable-autoexec --python-exit-code 1 \
  -P scripts/apply_condition.py -- \
  --blend "./envs/H01/environment.blend" \
  --condition examples/condition_h01_orange.json \
  --out-blend "./out/H01_orange_condition.blend" \
  --out-report "./out/H01_orange_report.json"
```

4. **Insert your own independently supplied character `.glb`** using `scripts/place_in_blender.py` at the coordinates recorded under `ACTOR_SPAWN_01` in `H01/environment.json`.
