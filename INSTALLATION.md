# Installation Guide

Stimulus Studio runs on **Windows**, **Linux**, and **macOS** using **Python 3.11+** with zero third-party runtime dependencies. **Blender 4.5 LTS+** is optional and required only when opening, editing, or rendering `.blend` scenes.

## 1. Install the Python Package

```bash
git clone https://github.com/brodie-neuro/stimulus-studio.git
cd stimulus-studio
python -m venv .venv
# Linux / macOS:
source .venv/bin/activate
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1

python -m pip install -e ".[dev]"
```

Offline installation (when `setuptools` is already installed locally):

```bash
python -m pip install --no-build-isolation --no-deps -e .
```

Verify installation and run the automated test suite:

```bash
stimulus-studio --version
pytest -v
```

## 2. Run the Zero-Download Self-Contained Example

Reviewers and new users can verify the full pipeline (synthetic humanoid GLB, rig mapping, motion QC, prop transfer, anonymisation, canonical `E04` condition resolution, variable-isolation audit, and 2×2×2 factorial dry run) without downloading any large archives or installing Blender:

```bash
python examples/run_self_contained_example.py
```

## 3. Selectively Install Modular Environments & Characters

Download only the individual `.zip` archives and `.sha256` files you need from [GitHub Releases](https://github.com/brodie-neuro/stimulus-studio/releases).

### Install one standalone environment (paths with spaces supported)

```bash
stimulus-studio environments install stimulus-studio-env-R01-v0.4.0.zip --dest "./My Lab Environments"
stimulus-studio environments validate R01 --env-root "./My Lab Environments" --recipe-fps 24
```

### Install with a shared CC0 asset library (deduplicated storage)

```bash
stimulus-studio environments install stimulus-studio-env-R01-v0.4.0.zip \
  --dest "./My Lab Environments" \
  --shared-assets "./Shared CC0 Library"
```

### Environment Variables & JSON Config

- `STIMULUS_STUDIO_ENVIRONMENTS` — Default installed environments directory
- `STIMULUS_STUDIO_ASSETS` — Shared CC0 asset library root
- `STIMULUS_STUDIO_BLENDER` — Explicit Blender executable path (otherwise auto-detected)
- `STIMULUS_STUDIO_CONFIG` — Path to a JSON config (`{"environments_root": "...", "asset_root": "..."}`)

## 4. Launch the Portable Researcher Studio Interface (Optional)

```bash
stimulus-studio studio --host 127.0.0.1 --port 8765
```

Then open `http://127.0.0.1:8765` in a web browser. The server binds strictly to loopback and never launches external executables automatically.

See also [`docs/installation_guide.md`](docs/installation_guide.md) and [`RESEARCHER_QUICKSTART.md`](RESEARCHER_QUICKSTART.md).
