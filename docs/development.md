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

CI evidence for the scored revision (run URL, Node version, and 36-test totals)
is recorded in [ci-evidence.md](ci-evidence.md). The workflow runs the same
command on Node 20.

## Offline Pilot Evaluation

`tools/evaluate_pilots.py` compares a tracked contender under `models/contenders/`
with a seeded uniform random baseline using the local environment and CPU
`onnxruntime` only. It needs no browser, network, Piper, audio, or `_site/`
artifacts:

```sh
python3 -m venv /tmp/rl-eval-venv
/tmp/rl-eval-venv/bin/python -m pip install -r requirements-eval.txt
/tmp/rl-eval-venv/bin/python tools/evaluate_pilots.py --model miftakhov,ashbellett --seeds 0-9
```

See [policy-eval.md](policy-eval.md) for observation scaling, action selection,
reward/outcome definitions, seeded reset behavior, tracked-contender versus
build-time PPO provenance, optional voice notes, and the recorded episode tables.

## Project Layout

- `index.html` — static cabinet shell and screens.
- `src/main.js` — entry point, boot, event wiring, animation loop.
- `src/policy.js`, `src/models.js` — ONNX model loading and inference.
- `src/solo.js`, `src/match.js` — Solo Flight and Tournament engines.
- `src/python.js` + `src/py/setup.py` — Pyodide bridge and Python bootstrap.
- `data/*.json` — model catalog, hazards, arenas, leaderboards.
- `config/default.toml` — default run settings.
