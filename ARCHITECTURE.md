# Stimulus Studio Architecture

Stimulus Studio is organized as a modular, cross-platform Python 3.11+ research software package (zero runtime third-party dependencies) paired with machine-readable schemas, optional headless Blender 4.5+ automation helpers, a portable localhost browser interface, and independently downloadable GitHub Release asset archives.

## Directory Layout

```text
stimulus-studio/
├── src/stimulus_studio/          # Core Apache-2.0 Python package (stdlib only)
│   ├── portable.py               # Strict GLB 2.0 loader, inspector, sampler-safe baker & atomic exporter
│   ├── anonymize.py              # Binary-preserving GLB identifier anonymiser & token leak scanner
│   ├── characters.py             # Neutral character catalog (C1..C6, ML1, ML2) & 22-clip inventory
│   ├── rig_map.py                # Humanoid glTF skeleton mapper (roles, VRM/Mixamo, accessory separation)
│   ├── motion.py                 # Multi-cycle linear walk QC at 30 Hz and 60 Hz
│   ├── contact.py                # Deterministic spherical prop-transfer & two-link elbow solver
│   ├── demo_motion.py            # Synthetic skeleton-only GLB fixture generator
│   ├── experiment.py             # Non-visual factorial recipe planner, FPS validator & CSV/TSV writer
│   ├── cli.py                    # Unified CLI entry point (`stimulus-studio`)
│   └── environments/             # Modular environment subsystem
│       ├── registry.py           # Canonical E01–E17 (R01–L04) registry & BYOE extension
│       ├── loader.py             # Cross-platform pathlib resolution, space-safe paths & Blender detection
│       ├── manifest.py           # Streaming SHA-256 checksums & Apache/CC0 licence-separation validator
│       ├── validation.py         # Dynamic package validation, semantic IDs, zero-character & FPS checks
│       ├── packaging.py          # Standalone & shared-library packager + zip-slip-safe installer
│       ├── placement.py          # Metre coordinates, 11 non-rendering markers & cylinder proxy clearance
│       ├── cameras.py            # Research camera solver (4K/2.0 m, matrices, explicit conflict reporting)
│       ├── props.py              # 10 CC0 procedural common props & tested hinge/slide constraints
│       ├── lighting.py           # Blackbody Kelvin-to-RGB, intensity & time-of-day isolation
│       └── conditions.py         # Reproducible JSON condition resolver, departures log & isolation audit
├── studio/                       # Portable localhost web UI & stdlib server (`stimulus-studio studio`)
├── characters/                   # Neutral character manifest & BYOC/Release documentation
├── environments/                 # Canonical E01–E17 environment manifest & Release download metadata
├── motions/                      # 22-clip embedded animation inventory metadata
├── props/                        # Reusable CC0 common prop catalog JSON
├── materials/                    # CC0 PBR material provenance index
├── schemas/                      # JSON Schema (Draft 2020-12) definitions
├── examples/                     # Zero-large-asset reviewer example & condition JSON templates
├── experiments/                  # Neutral factorial condition templates
├── scripts/                      # Optional headless Blender 4.5+ automation helpers
├── benchmarks/                   # Measured environment & synthetic motion QC benchmarks
├── paper/                        # SoftwareX / JOSS technical manuscript workspace
├── tests/                        # Pure-Python + optional Blender pytest suite
└── docs/                         # Detailed domain guides & provenance documentation
```

## Capability Maturity Matrix

| Capability | Status | Authoritative Module(s) / Evidence |
| --- | --- | --- |
| Portable GLB 2.0 inspection, sampler-safe transform baking, material/PNG baking & atomic export | **Implemented** | `portable.py`, `tests/test_portable.py` |
| Binary-preserving GLB personal-name anonymisation & leak scanning | **Implemented** | `anonymize.py`, `tests/test_consolidation.py` |
| Humanoid skeleton mapping (88 roles + accessory separation), linear walk QC, & spherical prop-target math | **Implemented** | `rig_map.py`, `motion.py`, `contact.py`, `demo_motion.py`, `tests/test_motion.py` |
| 17 standalone CC0 environments (`E01`–`E17`), portable packaging, SHA-256 install, & BYOE registration | **Implemented** | `environments/{registry,loader,manifest,validation,packaging}.py`, Release `v0.4.0` |
| Metre-scale staging markers, standing-volume proxy clearance, & standardized 4K/2.0 m research cameras | **Implemented** | `environments/{placement,cameras}.py`, `scripts/standardize_environment.py` |
| 10 reusable CC0 props, 35 Blender-tested environment prop/door controls, Kelvin lighting, & isolated conditions | **Implemented** | `environments/{props,lighting,conditions}.py`, `scripts/apply_condition.py` |
| Non-visual factorial experiment planning, seeded schedules, matched-pair audits, & explicit FPS validation | **Implemented** | `experiment.py`, `tests/test_experiment.py` |
| Portable researcher localhost Studio web interface (catalogs, condition builder, factorial dry-run) | **Implemented (non-rendering)** | `studio/server.py`, `studio/static/` |
| Headless Blender actor placement & condition application | **Implemented (CLI scripts)** | `scripts/place_in_blender.py`, `scripts/apply_condition.py` |
| Interactive 3D WebGL viewport, real-time facial expression/gaze authoring & live rendering queue | **Partially implemented (local desktop app only)** | Desktop Studio remains local due to unverified assets & Windows-only hooks; portable web UI currently covers planning & condition resolution |
| General motion retargeting across arbitrary rigs, full rigid-body physics, & geometry-verified live contact | **Planned** | Documented in `ROADMAP.md` and `docs/limitations.md` |

## Cross-Platform Portability Contract

- All paths use `pathlib.Path` with POSIX-normalized relative metadata (`//assets/...`) and full support for directory names containing spaces.
- Configurable roots via CLI flags (`--env-root`, `--asset-root`, `--shared-assets`, `--config`), environment variables (`STIMULUS_STUDIO_ENVIRONMENTS`, `STIMULUS_STUDIO_ASSETS`, `STIMULUS_STUDIO_BLENDER`, `STIMULUS_STUDIO_CONFIG`), and zero personal usernames, drive letters, or private VM addresses.

See also [`docs/architecture.md`](docs/architecture.md) and [`docs/environments_api.md`](docs/environments_api.md).
