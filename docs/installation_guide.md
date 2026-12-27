# Installation Guide (Non-Specialists & Research Laboratories)

This guide explains how to install Stimulus Studio and download standalone 3D environments on **Windows**, **Linux**, or **macOS** without requiring any private repositories, cloud accounts, or paid add-ons.

## Prerequisites

1. **Python 3.11 or newer** — required for the `stimulus-studio` CLI and Python API (uses the Python standard library only; zero third-party runtime dependencies).
2. **Blender 4.5 LTS or newer** *(optional; only required to open, edit, or render `.blend` environments)* — download free from https://www.blender.org/download/.

## 1. Install the Stimulus Studio Python package

```bash
git clone https://github.com/brodie-neuro/stimulus-studio.git
cd stimulus-studio
python -m pip install -e ".[dev]"
```

For offline laboratories where `setuptools` is already installed locally:

```bash
python -m pip install --no-build-isolation --no-deps -e .
```

Verify the installation:

```bash
stimulus-studio --version
stimulus-studio environments list
```

## 2. Download and install one standalone environment

Large `.blend` files and PBR textures are **not** stored inside Git history. Instead, each environment is published as an independently downloadable `.zip` archive with a companion `.sha256` checksum on the [GitHub Releases](https://github.com/brodie-neuro/stimulus-studio/releases) page.

1. Download a release archive (for example `stimulus-studio-env-H01-v0.4.0.zip`) and its `.sha256` checksum file.
2. Verify the archive checksum (optional — `install` verifies every internal file automatically):
   - **Windows PowerShell:** `Get-FileHash .\stimulus-studio-env-H01-v0.4.0.zip -Algorithm SHA256`
   - **Linux / macOS:** `sha256sum -c stimulus-studio-env-H01-v0.4.0.zip.sha256`
3. Install the environment into any directory (paths containing spaces are fully supported):

```bash
stimulus-studio environments install stimulus-studio-env-H01-v0.4.0.zip --dest "./My Lab Environments"
```

This extracts `H01/` safely, verifies every file against `checksums.sha256`, confirms zero missing dependencies and zero character assets, and prints a JSON validation summary.

4. Open `./My Lab Environments/H01/environment.blend` directly in Blender 4.5 LTS. All CC0 PBR textures and HDRIs resolve automatically via relative `//assets/...` paths with **zero** internet access required afterwards.

## 3. Shared CC0 asset library mode (for laboratories using multiple environments)

If your laboratory installs several environments and wants to avoid duplicating shared CC0 textures, pass `--shared-assets` when installing or validating:

```bash
stimulus-studio environments install stimulus-studio-env-R01-v0.4.0.zip \
  --dest "./My Lab Environments" \
  --shared-assets "./Shared CC0 Assets"
```

You can also point Stimulus Studio at your directories globally via environment variables or a JSON configuration file:

- `STIMULUS_STUDIO_ENVIRONMENTS` — default root directory for installed environments
- `STIMULUS_STUDIO_ASSETS` — shared CC0 asset library root
- `STIMULUS_STUDIO_BLENDER` — explicit path to your `blender` executable (auto-detected if on `PATH`)
- `STIMULUS_STUDIO_CONFIG` — path to a JSON file containing `{"environments_root": "...", "asset_root": "..."}`

## 4. Validate installed environments

```bash
# Validate a single environment and verify frame-rate alignment
stimulus-studio environments validate H01 --env-root "./My Lab Environments" --recipe-fps 24

# Validate every installed environment in a directory
stimulus-studio environments validate-all --env-root "./My Lab Environments"
```
