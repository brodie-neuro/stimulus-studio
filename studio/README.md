# Portable Studio Interface (`studio/`)

`studio/` provides a lightweight, cross-platform, localhost-only web interface built solely on the Python 3.11+ standard library (`http.server`) and vanilla HTML/JavaScript.

- Zero hardcoded local paths, zero private character names, and zero third-party web server dependencies.
- Never spawns external GUI executables automatically.
- Launch via:

```bash
stimulus-studio studio --host 127.0.0.1 --port 8765
```

Then open `http://127.0.0.1:8765` in your browser to browse canonical `E01`–`E17` environments, reusable CC0 props, neutral character & clip inventories, build and resolve condition JSONs, and run non-visual factorial dry runs.
