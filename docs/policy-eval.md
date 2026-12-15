# Offline pilot evaluation

`tools/evaluate_pilots.py` compares a tracked ONNX pilot with a seeded uniform
random baseline inside the repository's local LunarLander environment. It is
fully offline: no browser, Pyodide, ONNX Runtime Web CDN, network fetch, audio,
Piper, or generated `_site/` / `build/` artifact is used.

## Environment, observations and reward

The environment is `LunarLander(render_mode=None)` from `lunar_lander_local.py`
with the default gravity `-10.0` and the four-action discrete action space.
`render_mode=None` means pygame is not imported. The local `gymnasium` shim is
not the upstream Gymnasium package; it provides the reset/step contract used by
the cabinet.

`step()` emits eight float32 observation values, already scaled. No additional
normalization is applied before feeding them to an ONNX pilot, and the browser
runtime has no `VecNormalize` wrapper (`tools/export_lunarlander_policy.py`
rejects one).

| Index | Value | Scaling in `LunarLander.step()` |
| ---: | --- | --- |
| 0 | Horizontal position | `(pos.x - 10) / 10` (center of pad is 0) |
| 1 | Vertical position | `(pos.y - (helipad_y + 18/30)) / (400/30/2)` |
| 2 | Horizontal velocity | `vel.x * 10 / 50` |
| 3 | Vertical velocity | `vel.y * (400/30/2) / 50` |
| 4 | Angle | raw radians |
| 5 | Angular velocity | `20 * angular_velocity / 50` |
| 6 | Left-leg ground contact | `0.0` or `1.0` |
| 7 | Right-leg ground contact | `0.0` or `1.0` |

Declared observation bounds are `[-1.5, -1.5, -5, -5, -pi, -5, 0, 0]` to
`[1.5, 1.5, 5, 5, pi, 5, 1, 1]`.

Reward uses a shaping delta plus engine costs:

- `shaping = -100*sqrt(x² + y²) - 100*sqrt(vx² + vy²) - 100*|angle| + 10*left_leg + 10*right_leg`
- `reward = (0 on the first step, otherwise shaping - previous_shaping) - 0.30*main_power - 0.03*side_power`
- Crash (`game_over` or `|x| >= 1`) sets `terminated=True` and replaces the step reward with `-100`.
- A stable pad landing (both legs down, in the landing zone, small speed/angle/angular speed) held for 25 steps sets `terminated=True` and replaces the step reward with `+100`.
- Reaching 1000 steps sets `truncated=True`.

The evaluator classifies **outcome independently of return**:

- `landed`: `terminated` and the terminal step reward is `> 0`.
- `crashed`: `terminated` for any other reason (including a crash after positive shaping return).
- `timeout`: `truncated` at the 1000-step limit, even when shaping produced a positive return.

## Seeded reset and baseline

`LunarLander.reset(seed=seed)` seeds the local shim's `np_random` with
`numpy.random.default_rng(seed)`. Reset also advances one no-op frame (action 0)
and returns the resulting observation, matching the browser environment.

For each seed the evaluator creates separate fresh pilot and baseline
environments, resets both with the same seed, and raises if their initial
observations are not bitwise-equal float32 arrays. The pilot acts
deterministically; the baseline samples uniform legal actions `0..3` from an
**independent** RNG, `numpy.random.default_rng(1000 + seed)`, so baseline actions
do not consume the environment's random stream.

PyPyBox2D's broad phase stores candidate contact pairs in a Python `set`
(`pypybox2d/broadphase.py`), whose iteration order depends on object addresses
and can perturb a trajectory between runs. For evaluation only, the script
substitutes an insertion-ordered pair container before creating environments so
repeated runs produce identical episodes. The physics rules are unchanged.

## Action selection and mapping

`src/models.js` runs the actor graph on `[batch, 8]` float32 observations with
input name `observation` and output name `logits` (`[batch, 4]` float32). Both
`chooseModelActions` and `chooseModelDecision` select `argmax` over the four
logits; the softmax in `src/policy.js` is only for the UI inspector and is not
used for control. The evaluator uses the same deterministic argmax.

| Action index | Browser label | LunarLander meaning |
| ---: | --- | --- |
| 0 | COAST | do nothing |
| 1 | LEFT | side thruster / rotate left |
| 2 | BURN | main engine |
| 3 | RIGHT | side thruster / rotate right |

## Model provenance

Eight contender ONNX files are tracked in git under
`models/contenders/<id>/`. Attribution comes from
`tools/write_model_manifest.py` / `data/models.json`; they are upstream
checkpoints exported to the `observation -> logits` contract, not trained by
this repository.

| Id | Algorithm | Source |
| --- | --- | --- |
| `ashbellett` | DQN | https://github.com/ashbellett/reinforcement-learning |
| `cpow` | Extended DQN | https://github.com/cpow-89/Extended-Deep-Q-Learning-For-Open-AI-Gym-Environments |
| `khordoo` | n-step DQN | https://github.com/khordoo/Deep-Reinforcement-Learning-with-PyTorch |
| `miftakhov` | Dueling Double DDQN | https://github.com/RMiftakhov/LunarLander-v2-drlnd |
| `nikhilbarhate` | Actor-Critic | https://github.com/nikhilbarhate99/Actor-Critic |
| `sanket` | DQN | https://github.com/sanketsans/openAIenv |
| `udacity` | DQN | https://github.com/udacity/deep-reinforcement-learning |
| `xinliyu` | DQN | https://github.com/XinLiYu/RL-Projects |

The default browser pilot (`ppo`, `jpeckenpaugh sb3 PPO`, author `seekdepth`) is
different: `models/ppo-LunarLander-v2` is a submodule pinned at
`ecea4dc7b48b022039f71c5132f3cf15ee8a87e2` and its ONNX payload is **not tracked
in git**. `build_site.sh` downloads it from Hugging Face at the revision in
`models/onnx-revision.txt` during a site build. `tools/export_lunarlander_policy.py`
documents the local export path: it exports only the Stable-Baselines3
(`2.0.0a5`) actor network to opset 17 with `observation`/`logits` names, records
raw unnormalized observations and the action mapping, and validates ONNX logits
and actions against SB3/PyTorch. `--model ppo` in the evaluator is therefore
optional and only works when the exported file exists at
`models/ppo-LunarLander-v2/ppo-LunarLander-v2.onnx`; it reports a clear error
when the file is absent or is an LFS pointer, and never reads generated
`_site/` or `build/` copies.

## Voice and Piper are optional

Runtime announcer clips are committed WAV files under `assets/voice/` and are
played by the browser audio module. Piper is only needed to regenerate lines
with `tools/gen_voice_lines.py`. The evaluator imports none of the audio or
browser modules and works with no voice assets or Piper installation.

## Reproducing the evaluation

```sh
python3 -m venv /tmp/rl-eval-venv
/tmp/rl-eval-venv/bin/python -m pip install -r requirements-eval.txt
/tmp/rl-eval-venv/bin/python tools/evaluate_pilots.py --model miftakhov,ashbellett --seeds 0-9
```

`requirements-eval.txt` contains only `numpy`, `onnxruntime==1.19.2`, and the
bundled `third_party/wheels/pypybox2d-2.1.post331-py3-none-any.whl`. Torch,
Stable-Baselines3, pygame, and `requirements-policy-export.txt` are not needed
for evaluation. Use `--seeds 0-4` for a shorter check, `--model <id>` with any
tracked contender (repeat or comma-separate for several), and `--out <path>` to
write the Markdown report while still printing it to stdout.

## Recorded results

Seed range `0-9`, command:

```sh
tools/evaluate_pilots.py --model miftakhov,ashbellett --seeds 0-9
```

Recorded with Python 3.9.6, numpy 2.0.2, onnxruntime 1.19.2. Both pilots and
the baseline share identical per-seed resets; baseline rows repeat across the
two tables because the random policy depends only on the seed.

### `miftakhov`

Artifact: `models/contenders/miftakhov/miftakhov-dueling-ddqn.onnx`  
SHA-256: `3a9d5a64b718004ec7bbc9a92cee7a75a8f75c6dbe6f98bb145261963f8685cb`

| Seed | Pilot steps | Pilot return | Pilot outcome | Random steps | Random return | Random outcome |
| ---: | ---: | ---: | --- | ---: | ---: | --- |
| 0 | 299 | 286.91 | landed | 62 | -142.72 | crashed |
| 1 | 349 | 244.98 | landed | 97 | -163.45 | crashed |
| 2 | 259 | 241.82 | landed | 93 | -158.12 | crashed |
| 3 | 280 | 230.99 | landed | 101 | -177.57 | crashed |
| 4 | 332 | 241.20 | landed | 106 | -116.67 | crashed |
| 5 | 373 | 259.86 | landed | 123 | -97.06 | crashed |
| 6 | 300 | 73.48 | crashed | 96 | -317.90 | crashed |
| 7 | 193 | 38.45 | crashed | 85 | -133.29 | crashed |
| 8 | 226 | 59.13 | crashed | 63 | -199.29 | crashed |
| 9 | 349 | 299.14 | landed | 98 | -285.99 | crashed |

| Policy | Episodes | Landed | Crashed | Timeout | Mean return | Min return | Max return |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Pilot | 10 | 7 | 3 | 0 | 197.60 | 38.45 | 299.14 |
| Random baseline | 10 | 0 | 10 | 0 | -179.21 | -317.90 | -97.06 |

### `ashbellett`

Artifact: `models/contenders/ashbellett/ashbellett-dqn.onnx`  
SHA-256: `cdd7bb152d49b188ba2a2e764c2fa84482e725b252bca1e9605d57a95f44b075`

| Seed | Pilot steps | Pilot return | Pilot outcome | Random steps | Random return | Random outcome |
| ---: | ---: | ---: | --- | ---: | ---: | --- |
| 0 | 237 | 294.78 | landed | 62 | -142.72 | crashed |
| 1 | 233 | 268.23 | landed | 97 | -163.45 | crashed |
| 2 | 308 | 237.11 | landed | 93 | -158.12 | crashed |
| 3 | 382 | 236.56 | landed | 101 | -177.57 | crashed |
| 4 | 999 | 146.32 | timeout | 106 | -116.67 | crashed |
| 5 | 314 | 269.31 | landed | 123 | -97.06 | crashed |
| 6 | 296 | 48.60 | crashed | 96 | -317.90 | crashed |
| 7 | 256 | 262.77 | landed | 85 | -133.29 | crashed |
| 8 | 278 | 285.25 | landed | 63 | -199.29 | crashed |
| 9 | 305 | 308.27 | landed | 98 | -285.99 | crashed |

| Policy | Episodes | Landed | Crashed | Timeout | Mean return | Min return | Max return |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Pilot | 10 | 8 | 1 | 1 | 235.72 | 48.60 | 308.27 |
| Random baseline | 10 | 0 | 10 | 0 | -179.21 | -317.90 | -97.06 |

The tables show why outcomes must be read separately from returns: miftakhov
seeds 6–8 crashed despite positive shaping returns (`73.48`, `38.45`, `59.13`),
and ashbellett seed 4 timed out at step 999 with return `146.32`. Neither is a
landing. This is a smoke-scale comparison (10 seeds, one local POC environment,
upstream pretrained checkpoints); it is not a claim about training quality or
the browser PPO pilot.
