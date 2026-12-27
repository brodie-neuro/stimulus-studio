# Asset Licences, Provenance, and Redistribution Eligibility

Stimulus Studio enforces strict separation between original Apache-2.0 software and third-party models, textures, motion data, weights, and likenesses. An open-source code licence **never** automatically clears associated datasets, weights, textures, or human likenesses.

## Complete Component Licence & Redistribution Matrix

| Component | Upstream Source | Licence / Terms | Public Redistribution? | Attribution / Requirement |
| --- | --- | --- | :---: | --- |
| Original Python package, CLI, portable Studio UI, schemas, tests, Blender scripts, & procedural graphics | Stimulus Studio | **Apache-2.0** (`LICENSE`) | **Yes** | Preserve `LICENSE` and `NOTICE`. |
| 90 Poly Haven PBR texture sets (50), HDRIs (13), & 3D photogrammetry models (27) | Poly Haven (`https://polyhaven.com`) | **CC0-1.0** (Public Domain) | **Yes** (in Release `v0.4.0` env packs) | Retained strictly as CC0-1.0; never relicensed as Apache-2.0. Full SHA-256 inventory in `ASSET_MANIFEST.json`/`.csv`. |
| 10 Reusable common procedural props (`apple`..`bottle`) | Stimulus Studio procedural geometry | **CC0-1.0** | **Yes** | Procedural bmesh primitives with bottom-center pivots. |
| Google GNM v4 Head/Body code & official weights (`gnm_head.npz`, `gnm_openxr_head.npz`) | Google (`github.com/google/GNM`, `huggingface.co/google/gnm-v4`) | **Apache-2.0** (code + weights) AND **MIT** (Salvador Medina tongue meshes) | **Yes** (with attribution) | Preserve Apache-2.0 notice + Salvador Medina MIT notice in `NOTICE` and `THIRD_PARTY_NOTICES.md`. |
| Meta Momentum Human Rig (MHR v1.2.2) | Meta Platforms (`github.com/facebookresearch/MHR`) | **Apache-2.0** | **Yes** (with attribution) | Preserve Meta Apache-2.0 notice in `NOTICE`. |
| Microsoft Rocketbox / MoveBox rig & clip notices | Microsoft (`github.com/microsoft/Microsoft-Rocketbox`) | **MIT** | **Yes** (with MIT notice) | Preserve Copyright (c) 2020 Microsoft MIT notice. |
| CMU Graphics Lab Motion Capture Database (BVH conversion) | CMU / Bruce Hahne (`mocap.cs.cmu.edu`) | **Permissive custom notice** | **Yes** (with acknowledgment) | Include required NSF EIA-0196217 acknowledgment in `NOTICE`. |
| Anonymised Character `C1` (`C1.glb`) | Owner-authorised likeness + GNM v4 (Apache-2.0) + procedural dermal/wardrobe shaders + 22 clips | **Mixed permissive (Apache-2.0 / MIT / CMU notice) + explicit owner likeness consent** | **Yes** (anonymised `C1` only in Release `v0.5.0`) | Zero personal names in filenames/metadata/GLB JSON; original source photos remain private and excluded. |
| Robotic Characters `ML1`, `ML2` (`ML1.glb`, `ML2.glb`) | Original Series 3 procedural robot shells (`0` images) + 88-joint rig + 22 clips | **Apache-2.0** (shells) + **MIT/CMU** (motion/rig notices) | **Yes** (Release `v0.5.0`) | Preserve `NOTICE` and `THIRD_PARTY_NOTICES.md`. |
| 100STYLE Motion Dataset | Mason, Starke, Komura (Zenodo `8127870`) | **CC-BY-4.0** | **Reference/diagnostic only** | Not bundled in public repo; cited with attribution. |
| Local Adult Characters `C2`–`C6` | Local development models with reference/generative facial textures | **Uncleared / restricted** | **NO (Excluded)** | Owner likeness consent does not cover other likenesses or unverified texture sources. Use BYOC instead. |
| Local Child Characters (`C7`, `C8`) | Local development models | **Uncleared / untouched** | **NO (Excluded)** | Not modified and not publicly distributed. |
| Local Speech Audio (Microsoft Edge Neural TTS) & unverified local audio | Microsoft Edge service / mixed | **Service terms (no CC0 grant)** | **NO (Excluded)** | Excluded from public distribution. |
| `FidelityLab/` experimental dependencies (`Humanoit`, `Unreal Engine` assets, `SAFE-Hair`, `NeDO` GPL-3.0, generative image references) | Various third-party publishers | **Restricted / Non-commercial / GPL / EULA** | **NO (Excluded)** | Kept strictly outside the public repository. |
| Fonts & Icons | Pure 5×7 NumPy pixel bitmaps & OS system fonts at runtime | **Apache-2.0 / System runtime only** | **0 fonts bundled** | Zero third-party font files are embedded in any `.blend` or repository file. |
| Blender 4.5 LTS | Blender Foundation | **GPL-2.0-or-later** | **Not bundled** | External user-installed dependency invoked via CLI subprocess only. |

## Machine-Readable Manifests & Notices

- [`LICENSE`](LICENSE) — Apache License, Version 2.0
- [`NOTICE`](NOTICE) — Required upstream attribution notices
- [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) — Detailed third-party licence records
- [`PROVENANCE.md`](PROVENANCE.md) — Software provenance & SoftwareX/JOSS generative-AI disclosure
- [`ASSET_MANIFEST.json`](ASSET_MANIFEST.json) & [`ASSET_MANIFEST.csv`](ASSET_MANIFEST.csv) — SHA-256 checksums, sizes, URLs, and usage records for all 510 environment asset files
- [`docs/environment_licenses.md`](docs/environment_licenses.md) — Per-environment audit & remediation log (including replacement of the earlier non-procedural `E16`/`L03` canvas image)
