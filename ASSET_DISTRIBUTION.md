# Modular Asset Distribution & Storage Requirements

Stimulus Studio keeps large `.blend` scenes, 2K PBR textures, HDRIs, photogrammetry meshes, and character `.glb` files **out of ordinary Git history**. The Git repository remains lightweight (`< 1 MB`), while researchers install only the individual environments and cleared characters they require from **GitHub Releases**.

## Distribution Architecture

1. **Selective per-asset archives:** Every environment (`E01`–`E17`) and every cleared character (`C1`, `ML1`, `ML2`) is packaged as an independently downloadable `.zip` archive accompanied by a `.zip.sha256` checksum file and an internal `checksums.sha256` manifest.
2. **Standalone vs. shared CC0 asset library:**
   - **Standalone mode (default):** Each environment `.zip` bundles every external CC0 texture, HDRI, and model it references under `<env_id>/assets/` with relative `//assets/...` paths inside `environment.blend`. Opens cleanly offline on any machine.
   - **Shared library mode (`--shared-assets <dir>`):** Laboratories installing multiple environments can sync shared CC0 assets into one deduplicated root to reduce storage overhead.
3. **Zero paid storage:** All archives are below GitHub Releases' 2.0 GB single-asset limit (largest archive is `637.29 MB`). Optional Zenodo archival DOI snapshots can mirror the exact same `.zip` + `.sha256` release bundles for long-term scholarly citation.

## Published Standalone Environment Archives (Release `v0.4.0`)

All 17 archives are live at `https://github.com/brodie-neuro/stimulus-studio/releases/tag/v0.4.0` (`42` total release assets including manifests, checksums, and HD overview previews):

| Canonical ID | Suite ID | Environment | `.blend` (MB) | Unpacked Pkg (MB) | Download `.zip` (MB) | External CC0 Files | Verified Clear | Tested Props | SHA-256 (prefix) |
| --- | --- | --- | ---: | ---: | ---: | ---: | :---: | ---: | --- |
| `E01` | `R01` | Robotics Cleanroom Laboratory | 0.65 | 90.71 | 90.51 | 15 | PASS | 3 | `9eb5477db1ab` |
| `E02` | `R02` | Automated Logistics Bay | 1.34 | 136.30 | 129.54 | 27 | PASS | 2 | `ed66d8ba3ffc` |
| `E03` | `R03` | Orbital Botanical Airlock | 1.36 | 184.62 | 180.79 | 38 | PASS | 3 | `387cdd0392aa` |
| `E04` | `H01` | Artisan Coffee Shop and Bakery | 82.15 | 646.94 | 637.29 | 94 | PASS | 3 | `8e91836dff77` |
| `E05` | `H02` | Heritage Reading Library | 82.10 | 535.47 | 525.89 | 75 | PASS | 3 | `b449c8cf2c3a` |
| `E06` | `K01` | Montessori Playroom | 73.32 | 540.31 | 531.19 | 64 | PASS | 4 | `0813644c0a5c` |
| `E07` | `K02` | Woodland Adventure Playground | 84.25 | 629.63 | 619.50 | 102 | PASS | 2 | `61d2fba01e68` |
| `E08` | `K03` | Children's Art Treehouse | 69.02 | 423.63 | 414.73 | 54 | PASS | 2 | `24f2d7e60b13` |
| `E09` | `S01` | UK High Street Junction & Crossing | 41.14 | 326.88 | 318.17 | 83 | PASS | 1 | `12b0749766de` |
| `E10` | `S02` | Baseball Diamond and Park | 90.55 | 488.42 | 484.39 | 69 | PASS | 1 | `cac5ac57e5ea` |
| `E11` | `S03` | Georgian Townhouse Porch | 44.29 | 444.12 | 441.22 | 83 | PASS | 1 | `379f08e17990` |
| `E12` | `S04` | Astronomical Observatory | 3.76 | 221.90 | 218.37 | 32 | PASS | 1 | `2675fc9112eb` |
| `E13` | `S05` | Architectural Gallery and Stairwell | 1.99 | 149.83 | 149.45 | 33 | PASS | 1 | `4597b95c18fc` |
| `E14` | `L01` | Mayfair Hotel Brass Lift | 3.56 | 244.93 | 244.69 | 27 | PASS | 2 | `cdd309f2b0b3` |
| `E15` | `L02` | Canary Wharf Steel Lift | 2.68 | 258.39 | 258.21 | 27 | PASS | 2 | `65b825d89eeb` |
| `E16` | `L03` | Kensington Heritage Lift | 3.96 | 259.72 | 259.27 | 32 | PASS | 2 | `a61def201ab1` |
| `E17` | `L04` | Nordic Oak Limestone Lift | 3.61 | 273.45 | 273.28 | 27 | PASS | 2 | `ffa087a1e4a7` |
| `E18` | `H03` | Suburban Driveway & Parked Hatchback (`v0.7.0`) | 83.92 | 762.20 | 751.00 | 156 | PASS | 5 | `209ebdbb4730` |
| `E19` | `H04` | Quiet Surface Car Park & Target Bay (`v0.7.0`) | 27.76 | 521.50 | 512.13 | 117 | PASS | 5 | `05ae5cbeffd5` |

- **Total across all 19 standalone archives (if downloading every environment independently):** `7.04 GB` compressed (`v0.4.0` `E01`–`E17` + `v0.7.0` `E18`–`E19`; most laboratories fetch only 1–2 archives via `stimulus-studio fetch E18 E19`).
- **Full deduplicated CC0 texture/HDRI/model library (90 Poly Haven sets):** `1.89 GB` (`510` files verified in `ASSET_MANIFEST.json`).

## Cleared Modular Character Archives (Release `v0.5.0`)

| Character ID | Type | `.glb` (MB) | Download `.zip` (MB) | Joints | Embedded Clips | Anonymisation / Personal Leaks |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| `C1` | Adult Human (owner-authorised likeness) | 24.68 | 13.69 | 88 mapped + 4 scarf accessory (92) | 22 | 115 JSON names anonymised; BIN buffer bit-identical; `0` leaks |
| `ML1` | Robotic Humanoid (Series 3 ceramic white) | 10.26 | 5.06 | 88 mapped | 22 | `0` leaks; `0` external images |
| `ML2` | Robotic Humanoid (Series 3 matte dark) | 10.69 | 5.26 | 88 mapped | 22 | `0` leaks; `0` external images |

- **Typical single-study minimal download:** 1 character (`5.1–13.7 MB`) + 1 environment (`90.5–637.3 MB`) + Python package (`< 1 MB`).
- **Zero-download software verification:** Run `python examples/run_self_contained_example.py` (`0` external downloads required).
