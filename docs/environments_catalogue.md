# Standalone Environment Catalogue & Benchmarks

Stimulus Studio provides **17 standalone editable Blender 4.5+ environments** distributed as independently downloadable, SHA-256-verified packages on [GitHub Releases](https://github.com/brodie-neuro/stimulus-studio/releases/tag/v0.4.0).

- **Zero characters or robots:** Every environment has `armature_count = 0`.
- **Verified third-party CC0 1.0 assets:** All external PBR textures, HDRIs, and photogrammetry models are verified CC0 1.0 Public Domain (never relicensed as Apache-2.0).
- **Consistent metre coordinates & cameras:** Every environment embeds 11 non-rendering `STAGING_MARKERS` and 4 standardized `RESEARCH_CAMERAS` (`CAMERA_STANDARD`, `CAMERA_WIDE`, `CAMERA_MEDIUM`, `CAMERA_CLOSE` at `2.0 m`, production `3840x2160`) alongside preserved artistic cameras.

## Overview Previews (GitHub Release Assets)

HD preview contact sheets (`1440x810` source renders) are attached directly to GitHub Release `v0.4.0` rather than committed into Git history:
- `All_8_New_Environments_Overview_HD.png` — Expanded Suite (`R01`–`R03`, `H01`–`H02`, `K01`–`K03`)
- `Environments_HyperReal_Overview_HD.png` — Original Five (`S01`–`S05`) + Mayfair Lift preview
- `Lift_4_Options_Comparison_HD.png` — Four Lift Interiors (`L01`–`L04`)

## Complete 17-Environment Benchmark & Staging Table

| ID | Environment | Suite | Native FPS | Primary Spawn (m) | Clear? | Tested Props | Orig `.blend` (MB) | Std `.blend` (MB) | Unique Meshes | Triangles | External Deps | Tex Disk (MB) | Load (s) |
| --- | --- | --- | ---: | --- | :---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `R01` | Robotics Cleanroom Laboratory | `expanded_8` | 24 | `[0.0, 0.0, 0.002]` | PASS | 3 | 0.66 | 0.65 | 612 | 86,586 | 15 | 88.41 | 0.095 |
| `R02` | Automated Logistics Bay | `expanded_8` | 24 | `[0.0, 0.0, 0.001]` | PASS | 2 | 1.44 | 1.34 | 2,477 | 232,376 | 27 | 133.26 | 0.365 |
| `R03` | Orbital Botanical Airlock | `expanded_8` | 24 | `[0.0, 0.0, 0.001]` | PASS | 3 | 1.37 | 1.36 | 426 | 359,782 | 38 | 218.77 | 0.088 |
| `H01` | Artisan Coffee Shop and Bakery | `expanded_8` | 24 | `[0.0, 0.0, 0.0]` | PASS | 3 | 82.18 | 82.15 | 660 | 5,035,083 | 94 | 578.30 | 0.451 |
| `H02` | Heritage Reading Library | `expanded_8` | 24 | `[0.0, -1.0, 0.0]` | PASS | 3 | 82.17 | 82.10 | 1,304 | 4,923,282 | 75 | 482.85 | 0.510 |
| `K01` | Montessori Playroom | `expanded_8` | 24 | `[0.0, -0.45, 0.013]` | PASS | 4 | 73.33 | 73.33 | 696 | 6,123,390 | 64 | 643.27 | 0.442 |
| `K02` | Woodland Adventure Playground | `expanded_8` | 24 | `[0.0, 0.0, 0.0]` | PASS | 2 | 84.29 | 84.25 | 294 | 36,828,656 | 102 | 874.44 | 0.494 |
| `K03` | Children's Art Treehouse | `expanded_8` | 24 | `[0.0, 0.0, 0.0]` | PASS | 2 | 69.07 | 69.02 | 650 | 20,372,721 | 54 | 431.50 | 0.392 |
| `S01` | UK High Street Junction and Pedestrian Crossing | `original_5` | 24 | `[0.0, -4.95, 0.009]` | PASS | 1 | 41.20 | 41.13 | 500 | 5,014,507 | 83 | 300.52 | 0.315 |
| `S02` | Baseball Diamond and Park | `original_5` | 24 | `[0.0, 0.0, 0.014]` | PASS | 1 | 90.57 | 90.55 | 130 | 12,836,684 | 69 | 367.71 | 0.478 |
| `S03` | Georgian Townhouse Porch | `original_5` | 24 | `[0.0, 1.5, 0.0]` | PASS | 1 | 45.08 | 44.30 | 345 | 1,918,148 | 83 | 435.77 | 0.360 |
| `S04` | Astronomical Observatory | `original_5` | 24 | `[0.0, -1.5, 0.003]` | PASS | 1 | 3.78 | 3.76 | 233 | 128,579 | 32 | 217.93 | 0.068 |
| `S05` | Architectural Gallery and Stairwell | `original_5` | 24 | `[0.0, 0.0, 0.0]` | PASS | 1 | 2.02 | 1.99 | 175 | 98,351 | 33 | 146.18 | 0.055 |
| `L01` | Mayfair Hotel Brass Lift | `lifts_4` | 24 | `[0.0, 0.0, 0.0]` | PASS | 2 | 243.20 | 3.56 | 297 | 110,862 | 27 | 241.31 | 0.213 |
| `L02` | Canary Wharf Steel Lift | `lifts_4` | 24 | `[0.0, 0.0, 0.0]` | PASS | 2 | 256.46 | 2.68 | 228 | 95,090 | 27 | 254.62 | 0.197 |
| `L03` | Kensington Heritage Lift | `lifts_4` | 24 | `[0.0, 0.0, 0.0]` | PASS | 2 | 258.52 | 3.96 | 311 | 114,868 | 32 | 248.90 | 0.208 |
| `L04` | Nordic Oak Limestone Lift | `lifts_4` | 24 | `[0.0, 0.0, 0.0]` | PASS | 2 | 271.48 | 3.61 | 262 | 101,306 | 27 | 269.57 | 0.210 |

## Key Placement Defect Fixes Verified

- **`H02` (Heritage Reading Library):** Nominal origin `(0, 0)` is occupied by the central reading table (`~0.76 m`) over a `12 mm` woven rug. Validated clear `ACTOR_SPAWN_01` is set to `(0.0, -1.0, 0.0)` (`0` collisions, `0.000 m` floor spread).
- **`K01` (Montessori Playroom):** Nominal origin `(0, 0)` is occupied by a play stool (`~0.292 m`). Independent 5-point foot-area probing of the initial candidate `(0.0, -0.5, 0.013)` detected a `33 mm` height drop at the southern edge of the `13 mm` wool rug into a floorboard seam; `ACTOR_SPAWN_01` was refined to `(0.0, -0.45, 0.013)` (`0` collisions, `0.000 m` floor spread across all 5 foot points).
- **`S01` (UK High Street Junction):** Nominal origin `(0, 0)` sits inside a parked vehicle; `ACTOR_SPAWN_01` is verified clear on the pedestrian crossing at `(0.0, -4.95, 0.009)`.
- **`L01`–`L04` (Four Lift Interiors):** Unpacking and relative-linking CC0 2K textures reduced `.blend` footprint from `1,029.66 MB` combined down to `13.81 MB` combined (`98.7%` reduction, zero visual change).

