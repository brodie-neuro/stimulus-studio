# Portable Researcher Studio UI (`studio/`)

Pure-Python 3.11+ standard-library localhost server and vanilla HTML/JS interface—zero machine-specific paths, zero third-party web frameworks, zero local rendering, and zero automatic desktop `.exe` launches.

## Launching

```bash
stimulus-studio studio --host 127.0.0.1 --port 8765 --assets-root ./study_assets
```

Then open `http://127.0.0.1:8765` in your browser.

## Capabilities

1. **Asset Library & Previews (`GET /api/assets/status`, `GET /api/previews/<env_id>/<file>.png`):** Displays local install status, exact archive sizes, copyable `stimulus-studio fetch <id>` commands, and sandboxed preview PNGs from installed environment packages.
2. **Condition Builder & Visual Variable-Isolation Diff (`POST /api/environments/diff-conditions`):** Compare Condition A vs. Condition B side-by-side and audit which parameters changed vs. stayed strictly controlled.
3. **Factorial Design & Remote GPU Batch Planner (`POST /api/batch/plan`):** Generates resumable `batch_manifest.json` and portable `render_batch.sh` / `render_batch.ps1` scripts for remote GPU nodes (`local_render_enabled: false`).
4. **Neutral Character & Clip Scope Inspector (`GET /api/characters`):** Lists `C1`–`C6`, `ML1`, `ML2`, accessory controls, and the 22-clip current inventory disclosure.
