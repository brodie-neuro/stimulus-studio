# Bring Your Own Character (BYOC) Guide

Stimulus Studio is designed so laboratories can supply **any** self-contained binary glTF 2.0 (`.glb`) humanoid or robotic character without modifying the core software or depending on the project's example characters.

## 1. Contract for Researcher-Supplied Characters

To interoperate cleanly with `portable`, `rig_map`, `motion`, `contact`, `anonymize`, and `scripts/place_in_blender.py`, a character asset must satisfy:

1. **Self-contained binary glTF 2.0 (`.glb`):**
   - No external URI references (`buffer.uri` and `image.uri` must be absent; all geometry and textures live inside the binary BIN chunk).
   - Valid JSON chunk with finite transforms, non-empty vertex buffers, and standard PBR metallic-roughness materials.
2. **Coordinate and unit conventions:**
   - Metres, Y-up (glTF 2.0 standard, converted to Z-up automatically on Blender import), facing `+Z` in rest pose with feet resting near `Y = 0.0`.
3. **Mapped skeletal roles (`stimulus_studio.rig_map`):**
   - The reference cast shares **88 mapped skeletal joints and controls** (pelvis/hips, spine chain, neck/head/eyes, clavicles/arms/hands with full 5-finger phalange chains, legs/feet/toes).
   - **Accessory structures:** Extra skin joints such as clothing or scarf articulation bones (e.g., `C1` has 4 additional scarf controls, 92 total skin joints) are permitted and explicitly classified as **accessory structures**. Always resolve joints semantically by role via `stimulus_studio.rig_map` — never hard-code raw joint array indices!
   - If your character uses custom bone names (e.g. Mixamo, Rigify, Ready Player Me, Rokoko, or lab-specific rigs), pass a JSON role-mapping file via `--mapping custom_map.json`.
4. **Neutral public identifiers (if sharing publicly):**
   - Assign neutral IDs (`C1`, `C2`, … for humans; `ML1`, `ML2`, … for robots). Never expose participant names, personal names, or local file paths in filenames or embedded glTF JSON fields.

## 2. Step-by-Step Verification Workflow

### Step A — Structural inspection

```bash
stimulus-studio inspect path/to/my_actor.glb
```

Prints JSON listing bones, detected anatomical landmarks, morph targets, embedded animation clips, material slots, embedded image count, and the file's SHA-256 digest.

### Step B — Strict skeleton mapping

```bash
stimulus-studio map-rig path/to/my_actor.glb --strict
```

Or with a custom bone-name mapping JSON (`{"hips": "mixamorig:Hips", "head": "mixamorig:Head", ...}`):

```bash
stimulus-studio map-rig path/to/my_actor.glb --mapping my_rig_map.json --strict
```

See [`docs/motion.md`](docs/motion.md) for the full canonical joint schema and hierarchy rules.

### Step C — Gait & contact quality control (`motion-qc`)

```bash
stimulus-studio motion-qc path/to/my_actor.glb --clip Walk_Cycle --speed 1.07
```

Measures pelvis vertical excursion, stride timing, foot ground-clearance/penetration, and foot-sliding across three linear cycles at 30 Hz and 60 Hz. Note that `motion-qc` verifies kinematic track metrics only — it does not validate biological realism or perceptual naturalness.

### Step D — Binary-preserving identifier anonymisation (before sharing)

If a DCC exporter embedded personal or project names in glTF mesh, node, material, image, or scene labels, redact them without touching vertices, skin weights, animations, or mapped skeletal bones:

```bash
stimulus-studio anonymize-glb raw_actor.glb C9_clean.glb \
  --neutral-id C9 \
  --redact "PersonalName,ProjectCode"
```

`anonymize-glb` refuses to overwrite existing files, verifies that zero redacted substrings remain anywhere in the glTF JSON, and asserts bit-for-bit equality (`bin_buffer_sha256`) of the binary BIN buffer before and after saving.

### Step E — Portable parameterised export (`portable.export`)

Adjust proportions (rest-pose and animation-channel joint scale/length baking without mutating shared samplers), toggle accessory visibility, or override PBR material colours/maps into a fresh atomic `.glb`:

```bash
stimulus-studio export C9_clean.glb C9_variant_a.glb --settings variant_settings.json
```

### Step F — Stage in any Stimulus Studio environment

```bash
blender --background ./envs/R01/environment.blend \
  --python scripts/place_in_blender.py -- \
  --actor C9_variant_a.glb \
  --clip Walk_Cycle \
  --save-blend ./staged_C9_E01.blend
```

## 3. Licensing, Likeness, and Ethics Responsibilities

- **Researcher responsibility:** When you bring your own character, **you** remain solely responsible for verifying upstream mesh, rig, texture, hair, clothing, and motion-capture licences as well as informed likeness consent and ethics approval for any identifiable human appearance.
- **No silent relicensing:** Packaging a third-party character alongside Stimulus Studio's Apache-2.0 software never converts that character to Apache-2.0. Document upstream licences explicitly in a `LICENSES/` folder or manifest alongside your archive.
- **Current animation inventory note:** The 22 embedded animation clips in the reference packs (`C1`, `ML1`, `ML2`) represent the current embedded animation inventory only — not a complete biomechanical movement system or 22 independently validated behaviours.
