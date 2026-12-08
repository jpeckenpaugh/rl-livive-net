# Developer Guide

## Local macOS Launcher

```sh
./run_local.sh
```

The launcher installs `numpy`, `pygame`, and the committed pure-Python PyPyBox2D wheel if missing. Python 3.9+ is recommended.

**Controls:** `←/→` rotate, `↑` main engine, `R` restart, `Esc` quit.

## Browser POC Build

```sh
bash install.sh
bash run.sh
```

Open `http://localhost:8787/`. The static page runs the Python environment in Pyodide with ONNX Runtime Web 1.19.2 for PPO inference.

## Running Tests

```sh
node --test tests/*.test.mjs
```

## Project Layout

- `index.html` — static cabinet shell and screens.
- `src/main.js` — entry point, boot, event wiring, animation loop.
- `src/policy.js`, `src/models.js` — ONNX model loading and inference.
- `src/solo.js`, `src/match.js` — Solo Flight and Tournament engines.
- `src/python.js` + `src/py/setup.py` — Pyodide bridge and Python bootstrap.
- `data/*.json` — model catalog, hazards, arenas, leaderboards.
- `config/default.toml` — default run settings.
