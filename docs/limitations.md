# Technical and Scientific Limitations

This document states explicitly what Stimulus Studio currently guarantees and what it does **not** claim.

## 1. Software verification vs. empirical validity
- Passing automated unit, geometry, clearance, checksum, and variable-isolation tests establishes **software and geometric contract compliance only**.
- It does **not** establish perceived photorealism, perceptual equivalence across environments, developmental suitability, or behavioural validity in human participant studies without domain-appropriate empirical norming and validation.

## 2. Environmental experimental confounds
- Matching camera projected actor height, lighting colour temperature, frame rate, and target prop anchor coordinates eliminates unintended software drift, but does **not** eliminate intrinsic physical confounds:
  - Switching environments alters background geometry, spatial frequency, visual clutter, and indirect diffuse bounce light even under identical key lighting.
  - Substituting props (`apple` vs. `orange`, `mug` vs. `bottle`) inherently alters colour, luminance, silhouette, and grasp affordance.
  - Matching projected actor height at different focal lengths alters perspective foreshortening; researchers should archive full camera intrinsics and extrinsics (`camera_to_world_4x4`, `intrinsics_3x3`) alongside stimuli.

## 3. Planned timing vs. measured timing & frame rates
- `stimulus_studio.experiment` is strictly a **non-visual planning and dry-run tool**; all dry-run timings carry `timing_basis = "planned"` and must never be reported as measured contact times.
- Standalone Blender environments default to `24 FPS`, while non-visual recipes default to `30 FPS`. Stimulus Studio blocks silent mismatches under `strict` mode and logs explicit departures under `explicit_override`, but researchers remain responsible for verifying frame-accurate motion sampling at their chosen target frame rate.

## 4. Environment geometry and hardware footprint
- Vegetation-rich exterior/window environments (`H01`, `H02`, `K01`, `K02`, `K03`, `S01`, `S02`, `S03`) retain full high-density CC0 photogrammetry foliage (`41–91 MB` `.blend`, up to `36.8M` instanced triangles in `K02`) to preserve visual quality; CPU Cycles rendering at `3840 × 2160` requires substantial compute time and `>= 16 GB` RAM.
- Interactive prop controls are only claimed where explicitly verified (`controls_tested = True`) for transform/hinge/slide/visibility actuation; full rigid-body physics or soft-body cloth/fluid simulation is not claimed.

## 5. Portable glTF 2.0 & third-party character separation
- `stimulus_studio.portable` targets standard glTF 2.0 metallic-roughness PBR materials and TRS transforms; custom viewport shaders and transient preview overrides are not guaranteed to transfer automatically.
- No character or robot assets are distributed with Stimulus Studio or inside any environment release archive. Users supplying external actors remain solely responsible for verifying character licences and likeness permissions.

## 6. Development maturity
- This repository (`v0.4.0`) is under active public development toward scholarly software publication (JOSS). Sustained public history, external review, and documented research applications are expected prior to final publication.
