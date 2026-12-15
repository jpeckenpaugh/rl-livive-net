<p align="center">
  <a href="https://www.livive.net/">
    <img src="docs/assets/livive-banner.png" alt="Livive — interactive portfolio of games, AI/ML, vision, language, and dev tools" width="100%">
  </a>
</p>

# rl-livive-net

A browser-based **LunarLander-v2 policy lab**: fly the lander yourself, co-pilot a
Stable-Baselines3 PPO policy, or race nine trained ONNX pilots through seeded
tournaments inside a retro arcade cabinet.

[![CI](https://github.com/jpeckenpaugh/rl-livive-net/actions/workflows/ci.yml/badge.svg)](https://github.com/jpeckenpaugh/rl-livive-net/actions/workflows/ci.yml)
[![Pages](https://github.com/jpeckenpaugh/rl-livive-net/actions/workflows/deploy.yml/badge.svg)](https://lunar.livive.net/)

**▶ [Play in the browser](https://lunar.livive.net/)** — fly solo, override the AI
mid-flight, and watch the live softmax policy inspector.

<p align="center">
  <a href="https://lunar.livive.net/">
    <img src="demos/latest/gallery/01-attract-cabinet.png" alt="Lunar Lander — Tournament Edition arcade cabinet title screen with attract mode" width="100%">
  </a>
</p>
<p align="center"><sub>Lunar Lander — Tournament Edition · <a href="https://lunar.livive.net/">Play live</a> · <a href="https://www.livive.net/p/rl-livive-net/">Livive project page</a></sub></p>

## What it is

- **Three flight modes.** Human pilot, co-pilot (the AI flies until you hold an
  arrow key), and AI pilot with live `COAST / LEFT / BURN / RIGHT` softmax bars
  and confidence sparklines.
- **Nine ONNX pilots.** The bundled Stable-Baselines3 PPO policy plus eight
  community DQN, dueling-DQN, n-step DQN, and actor-critic checkpoints,
  selectable at the cabinet.
- **Tournament play.** 1v1, 2v2, and a four-pilot cup across 10 seeded rounds,
  with house-rule hazards such as sensor fault, thruster fault, wind, and gravity.
- **Physics in the browser.** LunarLander-v2 runs through Pyodide and PyPyBox2D;
  inference runs on ONNX Runtime Web 1.19.2 — no server round-trips.
- **Cabinet polish.** Contextual announcer, leaderboards, telemetry, keyboard
  controls, and a Node test suite covering policy math, roster, storage, and fonts.

## Quick start

Browser build:

```sh
bash install.sh
bash run.sh        # serves http://localhost:8787/
```

Native desktop client (macOS, NumPy + pygame + PyPyBox2D):

```sh
./run_local.sh     # ←/→ rotate, ↑ thrust, R restart, Esc quit
```

Tests:

```sh
node --test tests/*.test.mjs
```

## Documentation

| Doc | Contents |
| --- | --- |
| [Development](docs/development.md) | local macOS launcher, browser build, test command, project layout |
| [Policy evaluation](docs/policy-eval.md) | offline ONNX pilot vs seeded random baseline, observation scaling, provenance, results |
| [CI evidence](docs/ci-evidence.md) | Actions run, Node version, and test totals for the scored commit |
| [Announcer copy](docs/announcer-copy-v2.md) | contextual commentary grammar, clip catalog, voice rules |

## Project layout

```
index.html      arcade cabinet shell and screens
src/            boot, policy inference, solo/match engines, rendering
styles/         cabinet, screens, pages, manual, and font CSS
data/           model catalog, hazards, tracks, branding, voice lines
models/         PPO policy submodule and eight ONNX contender checkpoints
gymnasium/      minimal Gymnasium-compatible LunarLander-v2 shim
assets/         bundled fonts and announcer voice clips
demos/          demo video and gallery screenshots
docs/           developer guide, announcer copy, Livive banner
tools/          policy export, voice generation, model manifest
tests/          Node unit tests and fixtures
test-runner/    containerized browser smoke runner
config/         default run settings
```

## License

No license has been declared for this repository.

-----

[![Mapped by AI-Atlas](https://getaiatlas.com/api/badge/jpeckenpaugh/rl-livive-net)](https://getaiatlas.com/projects/jpeckenpaugh/rl-livive-net)
