# Bring Your Own Environment (BYOE) Guide

Stimulus Studio allows laboratories to standardize, validate, package, and run experiments inside **any** custom Blender 4.5+ `.blend` scene using the exact same coordinate, camera, prop, lighting, and checksum pipeline as the 17 published environments (`E01`–`E17`).

For detailed worked prop-manipulation and condition-control tutorials, see [`docs/byoe_and_tutorials.md`](docs/byoe_and_tutorials.md).

## 1. Environment Contract

Every BYOE scene should adhere to these conventions:

1. **Right-handed metre units (Z-up, Blender standard):**
   - `1.0` scene unit = `1.0 m`, gravity along `-Z`, primary actor facing `-Y` toward the default camera (or aligned with `ACTOR_SPAWN_01` orientation).
2. **Strictly actor-free (`0` armatures):**
   - Keep characters and robots strictly separate from environment `.blend` files so character licences and rigs never leak into environmental packages.
3. **Standard non-rendering placement markers & research cameras:**
   - Placement markers (`Empty` objects, `hide_render = True`):
     - `ACTOR_SPAWN_01`, `ACTOR_SPAWN_02`, `ACTOR_SPAWN_03`, `ACTOR_EXIT_01`
     - `PROP_ANCHOR_01`, `PROP_ANCHOR_02`, `PROP_ANCHOR_03`
     - `INTERACTION_TABLE_01`, `INTERACTION_DOOR_01`
     - `WALKABLE_AREA`, `COLLISION_VOLUME`
   - Research cameras (coexisting alongside any artistic cameras):
     - `CAMERA_STANDARD` (full-body matched projected actor height)
     - `CAMERA_WIDE`, `CAMERA_MEDIUM` (upper-body), `CAMERA_CLOSE` (`2.0 m` close-detail evaluation distance)
     - Production resolution `3840×2160`; lightweight preview `1440×810`.
4. **Relative paths & cleared assets only:**
   - All external textures, HDRIs, and linked meshes must resolve via relative `//assets/...` paths with zero machine-specific drive letters, personal usernames, or `Temp` paths.
   - Verify third-party asset licences individually (CC0-1.0 preferred) and record them in `LICENSES/` + `checksums.sha256`.
5. **Explicit native FPS:**
   - Record `native_fps` (e.g. `24` or `30`) in `environment.json`. Never allow silent FPS mismatches with experimental recipes.

## 2. Step-by-Step Packaging Workflow

### Step 1 — Register your custom environment in a JSON registry

Create `my_environments.json`:

```json
{
  "environments": [
    {
      "env_id": "LAB_ROOM_01",
      "slug": "LAB_ROOM_01_Custom_Room",
      "title": "Custom Behavioral Testing Room",
      "suite": "custom",
      "category": "general",
      "native_fps": 24,
      "summary": "Controlled neutral testing chamber with table and sliding door."
    }
  ]
}
```

Inspect it via the CLI without modifying the package source:

```bash
stimulus-studio environments list --registry my_environments.json
stimulus-studio environments inspect LAB_ROOM_01 --registry my_environments.json
```

### Step 2 — Standardize coordinates, markers, cameras & clearance (Blender 4.5+)

Run the headless standardization script on your `.blend` (writes a fresh output `.blend` and JSON benchmark/clearance report without modifying your original file):

```bash
blender --background my_room_raw.blend \
  --python scripts/standardize_environment.py -- \
  --env-id LAB_ROOM_01 \
  --output-blend ./staged/LAB_ROOM_01.blend \
  --report-json ./staged/LAB_ROOM_01_report.json
```

This adds all 11 standard non-rendering markers, solves the 4 standardized research cameras, runs generic cylinder proxy standing-volume and foot-contact raycast checks (zero production characters loaded), sanitizes packed paths, and records triangle/vertex/texture metrics.

### Step 3 — Package into a portable archive with SHA-256 checksums

Standalone mode (bundles every external dependency under `LAB_ROOM_01/assets/`):

```bash
stimulus-studio environments package LAB_ROOM_01 \
  --source-blend ./staged/LAB_ROOM_01.blend \
  --asset-root ./my_cc0_assets \
  --dependencies-json ./staged/LAB_ROOM_01_deps.json \
  --metadata-json ./staged/LAB_ROOM_01_report.json \
  --output ./packages \
  --archive
```

Add `--shared-library` if you want a lightweight archive that resolves textures against a shared `--shared-assets <dir>` library instead of duplicating textures per environment.

### Step 4 — Install & validate offline in a fresh directory

```bash
stimulus-studio environments install ./packages/LAB_ROOM_01.zip --dest "./clean_envs"
stimulus-studio environments validate LAB_ROOM_01 --env-root "./clean_envs" --recipe-fps 24
```

### Step 5 — Use in factorial recipes and condition resolution

```bash
stimulus-studio dry-run \
  --actors C1,ML1 \
  --environments LAB_ROOM_01,E04 \
  --props apple,orange \
  --fps 24 \
  --output ./byoe_dry_run
```
