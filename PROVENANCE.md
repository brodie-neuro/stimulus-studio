# Provenance, Licensing, and AI Assistance Disclosure

## Software licence and provenance

- All Python source files, tests, CI workflows, and documentation in this repository are original code authored for the Stimulus Studio project and distributed under the **Apache License, Version 2.0** (`LICENSE`).
- The core package (`stimulus_studio`) depends solely on the Python 3.11+ standard library. Optional development testing uses `pytest`.
- The optional helper script `scripts/place_in_blender.py` targets the standard `bpy` Python API bundled with Blender 4.5 LTS.

## Separation from private and third-party assets

- This repository deliberately contains **no** character models, robot models, environments, textures, HDRIs, audio clips, motion capture datasets, or rendered stimuli.
- Researchers supplying their own assets (`C1`, `C2`, `E1`, `E2`, props, or motion clips) are responsible for verifying upstream licences, likeness rights, and redistribution terms for those files before sharing any derived exports.
- The portable GLB exporter (`stimulus_studio.portable`) embeds a neutral reminder in its output metadata that source rights must be checked before redistribution.

## Generative AI assistance disclosure

In accordance with transparent research software practice and the Journal of Open Source Software (JOSS) generative-AI guidance:

- Generative AI coding assistants were used during development of this repository to help draft, refactor, harden, document, and write automated tests for software modules (`portable.py`, `experiment.py`, `cli.py`, `place_in_blender.py`, tests, CI configuration, and documentation).
- All code, tests, security boundaries, and documentation were reviewed, verified via automated tests, and curated under maintainer responsibility before publication.
- No fabricated commit history, synthetic adoption claims, or unverified scientific claims are included in this repository.
- Contributors submitting pull requests who use generative AI tools are asked to disclose that assistance clearly in the pull request description and verify all submitted code and tests.
