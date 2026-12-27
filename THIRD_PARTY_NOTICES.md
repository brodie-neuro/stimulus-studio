# Third-Party Asset & Upstream Component Notices

Stimulus Studio's original Python software, portable localhost Studio UI, environment-standardization scripts, metadata schemas, and procedural graphics are licensed under the **Apache License, Version 2.0** (`LICENSE`).

Third-party textures, HDRI light probes, photogrammetry models, character rigs, model weights, and motion datasets referenced by Stimulus Studio are **not** relicensed under Apache-2.0. Each retains its original upstream licence documented below, in [`NOTICE`](NOTICE), in [`ASSET_LICENSES.md`](ASSET_LICENSES.md), and in [`ASSET_MANIFEST.json`](ASSET_MANIFEST.json) / [`ASSET_MANIFEST.csv`](ASSET_MANIFEST.csv).

---

## 1. Character Rigs, Weights, and Motion Notices (Applicable to Cleared Release `v0.5.0` Packs `C1`, `ML1`, `ML2`)

### Google Generic Neural Morphable Model (GNM v4)
- **Upstream:** https://github.com/google/GNM · https://huggingface.co/google/gnm-v4
- **Licence:** Apache License, Version 2.0 (code and official model weights `gnm_head.npz` / `gnm_openxr_head.npz`).
- **Embedded MIT subcomponent (tongue meshes):** Copyright (c) Salvador Medina, licensed under the MIT License (included per Google GNM v4 upstream model card).
- **Applies to:** Anonymised human character `C1`.

### Meta Momentum Human Rig (MHR v1.2.2)
- **Upstream:** https://github.com/facebookresearch/MHR
- **Licence:** Apache License, Version 2.0.
- **Applies to:** Reference anatomical proportion compatibility notices preserved in `NOTICE`.

### Microsoft Rocketbox / MoveBox
- **Upstream:** https://github.com/microsoft/Microsoft-Rocketbox
- **Licence:** MIT License — Copyright (c) 2020 Microsoft Corporation.
- **Applies to:** Rig compatibility and motion-retargeting notices accompanying `C1`, `ML1`, and `ML2`.

### CMU Graphics Lab Motion Capture Database (BVH Conversion)
- **Upstream:** http://mocap.cs.cmu.edu (BVH conversion by Bruce Hahne).
- **Required acknowledgment:** *The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217.*
- **Applies to:** Embedded motion clip provenance notices accompanying `C1`, `ML1`, and `ML2`.

### 100STYLE Motion Dataset (Reference / Diagnostic Only — Not Bundled)
- **Upstream:** Ian Mason, Sebastian Starke, Taku Komura (Zenodo record `8127870`).
- **Licence:** Creative Commons Attribution 4.0 International (CC-BY-4.0).
- **Scope:** Referenced for motion-diagnostic benchmarking only; no 100STYLE binary files are bundled in this repository.

---

## 2. Poly Haven Environment Assets — CC0 1.0 Universal (Public Domain Dedication)

- **Upstream provider:** Poly Haven (https://polyhaven.com)
- **Licence:** CC0 1.0 Universal — https://creativecommons.org/publicdomain/zero/1.0/
- **Verification method:** Direct API lookup against `https://api.polyhaven.com/info/<slug>` and `https://api.polyhaven.com/files/<slug>` plus local SHA-256 hashing of every distributed file.
- **Scope:** 90 verified CC0 asset sets (50 PBR texture sets, 13 HDRIs, 27 3D photogrammetry models), including the 9 sets previously omitted from early draft manifests (`cobblestone_02`, `dark_wooden_planks`, `flower_gazania`, `grass_bermuda_01`, `grass_medium_01`, `grass_medium_02`, `marble_tiles`, `red_bricks_04`, `wood_floor`).

| Asset ID | Category | Licence | Authors | Source URL | Files | Environments |
| --- | --- | --- | --- | --- | ---: | --- |
| `autumn_park` | hdri | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/autumn_park | 1 | *(shared library)* |
| `belfast_open_field` | hdri | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/belfast_open_field | 1 | *(shared library)* |
| `dancing_hall` | hdri | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/dancing_hall | 1 | L03 (E16) |
| `entrance_hall` | hdri | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/entrance_hall | 1 | S05 (E13) |
| `hotel_room` | hdri | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/hotel_room | 1 | L01 (E14) |
| `kloofendal_43d_clear_puresky` | hdri | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/kloofendal_43d_clear_puresky | 1 | S02, S03 |
| `kloofendal_48d_partly_cloudy_puresky` | hdri | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/kloofendal_48d_partly_cloudy_puresky | 1 | H01, H02, K01, K02, K03, R02, S01 |
| `large_corridor` | hdri | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/large_corridor | 1 | L02 (E15) |
| `photo_studio_loft_hall` | hdri | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/photo_studio_loft_hall | 1 | L04, R01 |
| `photo_studio_london_hall` | hdri | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/photo_studio_london_hall | 1 | *(shared library)* |
| `qwantani_afternoon_puresky` | hdri | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/qwantani_afternoon_puresky | 1 | *(shared library)* |
| `rogland_clear_night` | hdri | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/rogland_clear_night | 1 | R03, S04 |
| `urban_street_01` | hdri | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/urban_street_01 | 1 | *(shared library)* |
| `baseball_bat` | model | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/baseball_bat | 4 | *(shared library)* |
| `boulder_01` | model | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/boulder_01 | 4 | K02, S02 |
| `exterior_aircon_unit` | model | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/exterior_aircon_unit | 19 | *(shared library)* |
| `fancy_picture_frame_01` | model | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/fancy_picture_frame_01 | 7 | H01, H02, L03 |
| `fern_02` | model | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/fern_02 | 5 | K01, K02, R03, S02, S03 |
| `fir_sapling_medium` | model | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/fir_sapling_medium | 10 | H01, H02, K01, K02, K03, S02 |
| `flood_lights` | model | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/flood_lights | 10 | *(shared library)* |
| `flower_gazania` | model | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/flower_gazania | 6 | K02, R03 |
| `garden_hose_wall_mounted_01` | model | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/garden_hose_wall_mounted_01 | 5 | S03 |
| `grass_bermuda_01` | model | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/grass_bermuda_01 | 5 | K02 |
| `grass_medium_01` | model | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/grass_medium_01 | 6 | K02 |
| `grass_medium_02` | model | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/grass_medium_02 | 6 | K02 |
| `island_tree_01` | model | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/island_tree_01 | 11 | H01, H02, K01, K02, K03, S01, S02, S03 |
| `island_tree_02` | model | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/island_tree_02 | 3 | *(shared library)* |
| `metal_trash_can` | model | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/metal_trash_can | 8 | S01 |
| `modular_chainlink_fence` | model | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/modular_chainlink_fence | 10 | *(shared library)* |
| `modular_street_seating` | model | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/modular_street_seating | 15 | *(shared library)* |
| `painted_wooden_bench` | model | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/painted_wooden_bench | 4 | K02, S01, S02 |
| `periwinkle_plant` | model | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/periwinkle_plant | 7 | K01, K02, R03, S03 |
| `planter_box_01` | model | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/planter_box_01 | 5 | *(shared library)* |
| `potted_plant_02` | model | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/potted_plant_02 | 8 | H01, H02, K01, L01, L02, L03, L04, R03, S03, S04, S05 |
| `potted_plant_04` | model | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/potted_plant_04 | 4 | H01, H02, K01, K03, R03, S04, S05 |
| `street_lamp_01` | model | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/street_lamp_01 | 6 | H01, S01, S03 |
| `street_lamp_02` | model | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/street_lamp_02 | 6 | *(shared library)* |
| `utility_box_01` | model | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/utility_box_01 | 5 | R02, S01 |
| `water_manhole_cover` | model | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/water_manhole_cover | 5 | S01 |
| `wooden_picnic_table` | model | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/wooden_picnic_table | 9 | K02, S02 |
| `american_walnut_veneer` | texture | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/american_walnut_veneer | 3 | H01, L01 |
| `asphalt_02` | texture | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/asphalt_02 | 4 | K02, K03, S01, S03 |
| `asphalt_04` | texture | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/asphalt_04 | 4 | *(shared library)* |
| `bark_brown_02` | texture | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/bark_brown_02 | 4 | H01, H02, K01, K02, K03, S01, S02, S03 |
| `beige_wall_001` | texture | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/beige_wall_001 | 3 | H02, L01, L04, R02, S03 |
| `brick_pavement_02` | texture | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/brick_pavement_02 | 4 | *(shared library)* |
| `brick_wall_001` | texture | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/brick_wall_001 | 4 | S01 |
| `brown_leather` | texture | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/brown_leather | 3 | H02, L01, L02, S05 |
| `brown_mud_02` | texture | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/brown_mud_02 | 4 | R03, S01, S02, S03 |
| `brown_mud_dry` | texture | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/brown_mud_dry | 4 | K02, S02 |
| `clay_floor_001` | texture | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/clay_floor_001 | 4 | K02, S02 |
| `cobblestone_02` | texture | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/cobblestone_02 | 4 | H01 |
| `concrete_wall_007` | texture | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/concrete_wall_007 | 4 | R01, R02, S05 |
| `dark_wood` | texture | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/dark_wood | 4 | H01, H02, S01, S04, S05 |
| `dark_wooden_planks` | texture | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/dark_wooden_planks | 4 | H02, K03 |
| `dirty_concrete` | texture | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/dirty_concrete | 4 | R02, R03, S05 |
| `floor_tiles_06` | texture | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/floor_tiles_06 | 3 | *(shared library)* |
| `granite_tile` | texture | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/granite_tile | 3 | L01, L02, L03 |
| `granite_tile_02` | texture | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/granite_tile_02 | 4 | S01 |
| `grass_ground` | texture | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/grass_ground | 4 | H02, K01, K02, K03, S02, S03 |
| `grey_plaster` | texture | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/grey_plaster | 3 | *(shared library)* |
| `herringbone_parquet` | texture | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/herringbone_parquet | 4 | H01, S03, S04 |
| `large_sandstone_blocks` | texture | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/large_sandstone_blocks | 4 | H02, S01, S03 |
| `leafy_grass` | texture | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/leafy_grass | 4 | S02 |
| `leather_red_02` | texture | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/leather_red_02 | 2 | L03 |
| `marble_01` | texture | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/marble_01 | 3 | H01, L01, L03, L04, S04, S05 |
| `marble_tiles` | texture | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/marble_tiles | 3 | H01 |
| `metal_plate` | texture | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/metal_plate | 3 | L01, L02, L03, L04, R02 |
| `metal_plate_02` | texture | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/metal_plate_02 | 4 | H01, H02, R02, R03, S01, S02, S03, S04 |
| `oak_wood_planks` | texture | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/oak_wood_planks | 4 | K01, K02, K03, R02, S01, S03 |
| `painted_plaster_wall` | texture | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/painted_plaster_wall | 3 | H01, K01, K02, L03, S03, S04 |
| `plastered_wall` | texture | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/plastered_wall | 4 | *(shared library)* |
| `precast_stone_paving` | texture | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/precast_stone_paving | 4 | H01, H02, K02, S01, S03 |
| `red_brick` | texture | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/red_brick | 4 | *(shared library)* |
| `red_brick_03` | texture | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/red_brick_03 | 4 | H01, S01, S03 |
| `red_bricks_04` | texture | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/red_bricks_04 | 4 | H01 |
| `roof_slates_02` | texture | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/roof_slates_02 | 4 | *(shared library)* |
| `roof_slates_03` | texture | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/roof_slates_03 | 4 | S01 |
| `rusty_metal` | texture | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/rusty_metal | 4 | *(shared library)* |
| `sandstone_blocks_05` | texture | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/sandstone_blocks_05 | 4 | H01, H02, K02, S01 |
| `slate_floor_02` | texture | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/slate_floor_02 | 4 | K01, R01, S05 |
| `smoked_walnut_veneer` | texture | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/smoked_walnut_veneer | 3 | H02, L02, L03 |
| `sparse_grass` | texture | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/sparse_grass | 4 | *(shared library)* |
| `square_brick_paving` | texture | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/square_brick_paving | 4 | *(shared library)* |
| `terrazzo_tiles` | texture | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/terrazzo_tiles | 3 | L02, L04, R01 |
| `washed_grey_oak_veneer` | texture | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/washed_grey_oak_veneer | 3 | L02 |
| `white_oak_veneer` | texture | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/white_oak_veneer | 3 | H01, K01, K02, K03, L04, S02 |
| `white_plaster_02` | texture | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/white_plaster_02 | 3 | H01, K01, K03, L01, L02, L03, L04, R01, R03, S04 |
| `wood_floor` | texture | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/wood_floor | 4 | K03 |
| `wool_boucle` | texture | `CC0-1.0` | Poly Haven contributors | https://polyhaven.com/a/wool_boucle | 3 | H01, H02, K01, K02, K03, L04 |

---

## 3. Fonts, Photographs, Artwork, and Signage

- **Embedded `.blend` fonts:** `0` across all 17 standalone environments.
- **HUDs, signage, calibration boards, menu board, notebooks, drawings, star chart, and lift indicators/artworks:** Generated procedurally in Python (NumPy / Pillow / 5×7 pixel bitmap font) under Apache-2.0. No third-party photographs, proprietary signage, or uncleared AI-generated artworks are included in any released environment package.
- **Characters inside environments:** Strictly excluded (`0` armatures across all 17 standalone environments). Cleared characters (`C1`, `ML1`, `ML2`) are packaged independently in Release `v0.5.0`.
