# Contributing to Stimulus Studio

Contributions are welcome, including bug reports, test cases, documentation improvements, and software enhancements.

## Scope of this public repository

This repository contains **software, automated tests, and documentation only**.

- Do **not** commit binary character models, robot meshes, environment `.blend` files, textures, reference images, rendered videos, personal names, local filesystem paths, credentials, or third-party assets with uncleared licences.
- Automated tests must construct minimal synthetic fixtures in memory or temporary directories (`tmp_path`).

## Development setup

```bash
python -m venv .venv
# Activate your virtual environment, then:
python -m pip install -e ".[dev]"
pytest -v
```

## Coding and testing expectations

- Target **Python 3.11+** with zero mandatory third-party runtime dependencies in the core package (`stimulus_studio.portable` and `stimulus_studio.experiment`).
- Keep exports non-destructive: never overwrite existing output files unless explicitly requested, and never leave partial outputs on error.
- Keep timing semantics strict: dry-run planning code must label timings as `planned` (zero-based frames and seconds) and must never present a planned event time as `measured`.
- Add or update unit tests in `tests/` for every bug fix or feature, and verify `pytest -v` passes locally before opening a pull request.

## Pull request checklist

1. Explain the research or engineering problem solved and any new limitations introduced.
2. Confirm `pytest -v` passes cleanly on your branch.
3. Confirm no binary assets, local paths, personal data, or unreviewed third-party code are staged.
4. Disclose any generative AI assistance used while preparing the contribution (see [PROVENANCE.md](PROVENANCE.md)).

## Issue tracker

Please open issues on the GitHub issue tracker with minimal reproduction steps, Python version, operating system, and expected versus actual behaviour.
