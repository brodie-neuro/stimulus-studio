---
title: 'Stimulus Studio: Modular open-source software for reproducible 3D experimental stimulus authoring and verification'
tags:
  - Python
  - Blender
  - glTF 2.0
  - experimental design
  - cognitive neuroscience
  - reproducibility
authors:
  - name: Brodie Mangan
    affiliation: 1
affiliations:
  - name: Independent Research Maintainer (institutional metadata to be completed prior to submission)
    index: 1
date: 2026-12-27
bibliography: paper.bib
---

# Summary

Controlled 3D video and interactive scene stimuli are increasingly used in episodic memory, action perception, developmental psychology, and human-robot interaction research. However, ad-hoc 3D production workflows frequently couple character geometry, animation clips, room lighting, camera framing, and experimental condition tables inside opaque, machine-specific project files. **Stimulus Studio** is an Apache-2.0 Python 3.11+ research software package that decouples portable glTF 2.0 actor inspection/export, humanoid skeleton mapping and gait/contact quality control, standardized Blender 4.5+ environment packaging and camera calibration, isolated prop/lighting condition control, and non-visual factorial experiment planning.

# Statement of Need

Researchers who vary actor identity, environment, and manipulated objects independently must verify which physical and perceptual parameters actually remain constant across conditions. Uncalibrated cameras across scenes can cause the same 1.78 m actor to span anywhere from under 30% to over 80% of vertical frame height; mismatched frame rates (for example 30 FPS experimental scripts paired with 24 FPS scene files) silently shift event timings; and unverified asset trees prevent independent laboratories from reproducing stimuli cleanly. Stimulus Studio addresses these engineering gaps through pure-Python standard-library verification contracts, deterministic SHA-256 manifests, and optional headless Blender 4.5+ automation scripts.

# Architecture and Implemented Capabilities

1. **Portable glTF 2.0 inspection, anonymisation, and export (`portable.py`, `anonymize.py`):** Validates self-contained `.glb` containers, clones shared animation samplers safely, bakes proportion/visibility/material edits atomically, and strips identifying metadata without mutating binary mesh or animation buffers.
2. **Skeleton mapping and sampled motion QC (`rig_map.py`, `motion.py`, `contact.py`):** Maps humanoid skins to canonical joint roles while separating accessory joints, evaluates multi-cycle linear gait tracks at 30 Hz and 60 Hz, and tests deterministic two-link prop-transfer targets.
3. **Standalone environment registry, packaging, staging, cameras, and condition control (`environments/`):** Manages 17 standalone actor-free CC0 environments (`E01`–`E17`) plus Bring-Your-Own-Environment registration, metre-scale staging markers and standing-volume proxy clearance checks, a research camera solver with explicit mathematical conflict reporting, 10 reusable CC0 procedural props, blackbody Kelvin lighting, and variable-isolation auditing.
4. **Non-visual factorial experiment planning (`experiment.py`) and portable browser Studio (`studio/`):** Expands deterministic factorial designs with explicit `strict` / `explicit_override` frame-rate checks, matched-pair audits, and strictly `planned` event logs (`timing_basis = planned`).

# Verification and Scope Limitations

A self-contained zero-large-asset example (`examples/run_self_contained_example.py`) and automated `pytest` suite run across Linux and Windows CI runners (Python 3.11 and 3.12). Automated checks verify software contracts, SHA-256 integrity, standing clearance, camera projection math, and sampled synthetic gait metrics; they do **not** establish perceived realism or behavioural equivalence without empirical participant validation.

# Acknowledgements

See `NOTICE` and `THIRD_PARTY_NOTICES.md` for full upstream attributions including Poly Haven (CC0-1.0), Google GNM (Apache-2.0) [@ploumpis2026gnmhead], Meta MHR (Apache-2.0), Microsoft Rocketbox (MIT) [@gonzalezfranco2020rocketbox], and the CMU Graphics Lab Motion Capture Database (NSF EIA-0196217).
