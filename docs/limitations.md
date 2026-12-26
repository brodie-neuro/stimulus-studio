# Technical and Scientific Limitations

This document states explicitly what Stimulus Studio currently guarantees and what it does **not** claim.

## 1. Portable glTF 2.0 export approximations
- `stimulus_studio.portable` targets standard glTF 2.0 metallic-roughness PBR materials and TRS node/animation transforms.
- Custom viewport shaders, procedural skin warmth, iris colour overlays, live breathing offsets, manual preview poses, and transient gesture overrides are **not** guaranteed to transfer automatically into portable `.glb` exports.
- The exporter requires six canonical rig landmark names (`hips`, `head`, `left_hand`, `right_hand`, `left_foot`, `right_foot`) and TRS joint transforms (nodes defined via raw 4×4 `matrix` entries are rejected when targeted by proportion transforms). Arbitrary rig retargeting is not yet implemented.

## 2. Planned timing versus measured timing
- `stimulus_studio.experiment` is strictly a **non-visual planning and dry-run tool**.
- All event frames and timestamps in `recipe.json`, `trials.csv`, and `planned_events.tsv` represent **planned** targets (`timing_basis = "planned"`, zero-based frames and seconds).
- A dry run does **not** render video, run a motion engine, or evaluate 3D mesh contact geometry. Planned contact frames must never be reported in papers as measured contact times.

## 3. Experimental confounds and scientific validity
- Holding camera, lighting, duration, frame rate, motion clip, and planned timing constant across conditions does not remove physical differences intrinsic to manipulated factors. For example:
  - Swapping props (`apple` vs `orange`) inherently changes visual colour and shape.
  - Swapping actors (`C1` vs `C2`) can alter projected body size, silhouette, and trajectory reach if proportions differ.
  - Swapping environments (`E1` vs `E2`) changes background geometry and indirect illumination bounce even under identical key lighting.
- Passing automated tests establishes **software contract compliance only**. It does not establish perceived realism, perceptual equivalence, behavioural validity, or suitability for any specific participant study without domain-appropriate validation.

## 4. Assets and third-party rights
- No characters, robots, environments, or motion clips are included in this repository. Users supplying external assets are solely responsible for verifying licences, likeness permissions, and redistribution terms.

## 5. Development maturity
- This repository is in early public development (`0.1.0-dev`). Sustained public development history, community review, and documented genuine research use are expected prior to any scholarly software publication submission (such as JOSS).
