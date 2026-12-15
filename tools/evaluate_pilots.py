#!/usr/bin/env python3
"""Offline comparison of a tracked LunarLander ONNX pilot with a seeded baseline.

Uses the repository's local PyPyBox2D environment and CPU onnxruntime only:
no browser, no network downloads, no _site/build artifacts, and no audio,
Piper, or Pyodide dependencies.

Run:
    python3 tools/evaluate_pilots.py --model miftakhov,ashbellett --seeds 0-9
"""

from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

DEFAULT_MODEL = "miftakhov"
DEFAULT_SEEDS = "0-9"
MAX_STEPS = 1000
BASELINE_RNG_OFFSET = 1000
ACTION_LABELS = ("coast", "left", "burn", "right")
CONTENDERS_DIR = ROOT / "models" / "contenders"
PPO_PATH = ROOT / "models" / "ppo-LunarLander-v2" / "ppo-LunarLander-v2.onnx"
LFS_POINTER_PREFIX = b"version https://git-lfs.github.com/spec/v1"
INSTALL_HINT = "pip install -r requirements-eval.txt"


def parse_seeds(spec: str) -> list[int]:
    """Parse '0-9', '0,2,4', or a mixture such as '0,2-4' into sorted unique seeds."""
    seeds: set[int] = set()
    for raw_part in spec.split(","):
        part = raw_part.strip()
        if not part:
            raise ValueError(f"empty seed entry in {spec!r}")
        if "-" in part:
            start_text, end_text = part.split("-", 1)
            start, end = int(start_text), int(end_text)
            if start > end:
                raise ValueError(f"seed range is reversed: {part!r}")
            seeds.update(range(start, end + 1))
        else:
            seeds.add(int(part))
    if not seeds:
        raise ValueError("at least one seed is required")
    if any(seed < 0 for seed in seeds):
        raise ValueError("seeds must be non-negative integers")
    return sorted(seeds)


def tracked_models() -> dict[str, list[Path]]:
    """Map contender folder ids to their tracked ONNX files under models/contenders/."""
    models: dict[str, list[Path]] = {}
    if CONTENDERS_DIR.is_dir():
        for path in sorted(CONTENDERS_DIR.glob("*/*.onnx")):
            models.setdefault(path.parent.name, []).append(path)
    return models


def resolve_model(name: str) -> Path:
    """Resolve a tracked contender id, or the optional local PPO export."""
    if name == PPO_PATH.stem or name in ("ppo", "ppo-LunarLander-v2"):
        if not PPO_PATH.is_file():
            raise ValueError(
                "PPO is not a tracked offline artifact: models/ppo-LunarLander-v2 is an "
                "uninitialized submodule and build_site.sh downloads the ONNX from Hugging "
                "Face at the revision in models/onnx-revision.txt. Use a tracked contender "
                f"({', '.join(sorted(tracked_models()))}) or place the exported PPO file at "
                "models/ppo-LunarLander-v2/ppo-LunarLander-v2.onnx. Generated _site/build "
                "copies are intentionally not read."
            )
        if PPO_PATH.read_bytes()[:64].startswith(LFS_POINTER_PREFIX):
            raise ValueError(
                f"{PPO_PATH.relative_to(ROOT)} is a Git LFS pointer, not an ONNX payload. "
                "Fetch or export the real file, or evaluate a tracked contender."
            )
        return PPO_PATH

    contenders = tracked_models()
    matches = contenders.get(name, [])
    available = ", ".join(sorted(contenders))
    if not matches:
        raise ValueError(f"unknown model {name!r}; tracked contenders: {available}")
    if len(matches) > 1:
        paths = ", ".join(str(path.relative_to(ROOT)) for path in matches)
        raise ValueError(f"model id {name!r} matches multiple files: {paths}")
    return matches[0]


class _OrderedPairSet:
    """Insertion-ordered replacement for pypybox2d's hash-ordered pair set."""

    def __init__(self):
        self._items = {}

    def clear(self):
        self._items.clear()

    def add(self, item):
        self._items[item] = None

    def __contains__(self, item):
        return item in self._items

    def __iter__(self):
        return iter(self._items)


def make_broadphase_deterministic():
    """Pin PyPyBox2D contact-pair iteration order for reproducible episodes.

    pypybox2d.broadphase.BroadPhase stores candidate pairs in a Python set, so
    iteration order depends on object memory addresses and contact processing
    can vary between runs. Substituting an insertion-ordered container keeps
    pair reporting deterministic without changing the solver or environment
    rules.
    """
    import pypybox2d.broadphase as broadphase

    if getattr(broadphase.BroadPhase, "_rl_eval_ordered_pairs", False):
        return
    original_init = broadphase.BroadPhase.__init__

    def deterministic_init(self, *args, **kwargs):
        original_init(self, *args, **kwargs)
        self._pair_buffer = _OrderedPairSet()

    broadphase.BroadPhase.__init__ = deterministic_init
    broadphase.BroadPhase._rl_eval_ordered_pairs = True


def load_runtime():
    """Import evaluation-only dependencies with an actionable error if missing."""
    try:
        import numpy as np
        import onnxruntime as ort
        from lunar_lander_local import LunarLander
    except ImportError as exc:
        raise SystemExit(
            f"Missing evaluation dependency: {exc}\n"
            f"Install the offline evaluation requirements with: {INSTALL_HINT}"
        ) from exc
    make_broadphase_deterministic()
    return np, ort, LunarLander


def create_session(path: Path, ort):
    session = ort.InferenceSession(str(path), providers=["CPUExecutionProvider"])
    inputs = session.get_inputs()
    outputs = session.get_outputs()
    if len(inputs) != 1 or inputs[0].name != "observation":
        raise ValueError(f"{path.name}: expected one input named 'observation'")
    if len(outputs) != 1 or outputs[0].name != "logits":
        raise ValueError(f"{path.name}: expected one output named 'logits'")
    if len(inputs[0].shape) != 2 or inputs[0].shape[1] != 8:
        raise ValueError(f"{path.name}: expected observation shape [batch, 8], got {inputs[0].shape}")
    if len(outputs[0].shape) != 2 or outputs[0].shape[1] != 4:
        raise ValueError(f"{path.name}: expected logits shape [batch, 4], got {outputs[0].shape}")
    return session


def reset_env(LunarLander, seed: int):
    env = LunarLander(render_mode=None)
    observation, _ = env.reset(seed=seed)
    return env, observation.astype("float32", copy=True)


def rollout(env, observation, choose_action, max_steps: int):
    """Step until termination/truncation; return steps, total return and outcome."""
    total_return = 0.0
    for step in range(1, max_steps + 1):
        action = choose_action(observation)
        observation, reward, terminated, truncated, _ = env.step(action)
        total_return += float(reward)
        if terminated:
            outcome = "landed" if float(reward) > 0.0 else "crashed"
            return step, total_return, outcome
        if truncated:
            return step, total_return, "timeout"
    return max_steps, total_return, "timeout"


def evaluate_model(name: str, path: Path, seeds: list[int], np, ort, LunarLander):
    session = create_session(path, ort)

    def pilot_action(observation):
        batch = observation.reshape(1, 8).astype(np.float32, copy=False)
        logits = session.run(["logits"], {"observation": batch})[0][0]
        return int(np.argmax(logits))

    episodes = []
    for seed in seeds:
        pilot_env, pilot_obs = reset_env(LunarLander, seed)
        baseline_env, baseline_obs = reset_env(LunarLander, seed)
        if not np.array_equal(pilot_obs, baseline_obs):
            raise RuntimeError(f"seed {seed}: pilot and baseline started from different observations")

        rng = np.random.default_rng(BASELINE_RNG_OFFSET + seed)
        random_action = lambda _obs: int(rng.integers(0, 4))
        pilot_steps, pilot_return, pilot_outcome = rollout(
            pilot_env, pilot_obs, pilot_action, MAX_STEPS
        )
        baseline_steps, baseline_return, baseline_outcome = rollout(
            baseline_env, baseline_obs, random_action, MAX_STEPS
        )
        episodes.append({
            "seed": seed,
            "first_obs_sha256": hashlib.sha256(pilot_obs.tobytes()).hexdigest()[:12],
            "pilot": (pilot_steps, pilot_return, pilot_outcome),
            "baseline": (baseline_steps, baseline_return, baseline_outcome),
        })

    return {
        "name": name,
        "path": path.relative_to(ROOT).as_posix(),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "episodes": episodes,
    }


def summarize(rows):
    returns = [row[1] for row in rows]
    return {
        "episodes": len(rows),
        "landed": sum(1 for row in rows if row[2] == "landed"),
        "crashed": sum(1 for row in rows if row[2] == "crashed"),
        "timeout": sum(1 for row in rows if row[2] == "timeout"),
        "mean_return": sum(returns) / len(returns),
        "min_return": min(returns),
        "max_return": max(returns),
    }


def render_model(result, seeds, np, ort) -> str:
    lines = []
    lines.append(f"## Model: `{result['name']}`")
    lines.append("")
    lines.append(f"- Artifact: `{result['path']}`")
    lines.append(f"- SHA-256: `{result['sha256']}`")
    lines.append(f"- Deterministic policy: argmax over `logits` (`0=coast, 1=left, 2=burn, 3=right`)")
    lines.append(
        f"- Baseline: uniform legal random action from `numpy.random.default_rng({BASELINE_RNG_OFFSET} + seed)`"
    )
    lines.append(f"- Max steps per episode: {MAX_STEPS}")
    lines.append("")
    lines.append(
        "| Seed | Pilot steps | Pilot return | Pilot outcome | Random steps | Random return | Random outcome |"
    )
    lines.append("| ---: | ---: | ---: | --- | ---: | ---: | --- |")
    for row in result["episodes"]:
        pilot_steps, pilot_return, pilot_outcome = row["pilot"]
        base_steps, base_return, base_outcome = row["baseline"]
        lines.append(
            f"| {row['seed']} | {pilot_steps} | {pilot_return:.2f} | {pilot_outcome} "
            f"| {base_steps} | {base_return:.2f} | {base_outcome} |"
        )
    lines.append("")
    lines.append("| Policy | Episodes | Landed | Crashed | Timeout | Mean return | Min return | Max return |")
    lines.append("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for label, key in (("Pilot", "pilot"), ("Random baseline", "baseline")):
        summary = summarize([row[key] for row in result["episodes"]])
        lines.append(
            f"| {label} | {summary['episodes']} | {summary['landed']} | {summary['crashed']} "
            f"| {summary['timeout']} | {summary['mean_return']:.2f} "
            f"| {summary['min_return']:.2f} | {summary['max_return']:.2f} |"
        )
    lines.append("")
    lines.append(
        "Reset check: pilot and baseline initial observations were bitwise-equal float32 arrays for every seed."
    )
    lines.append("")
    lines.append(
        "Outcome is classified independently of return: `landed` requires `terminated` with terminal "
        "reward > 0; `crashed` is any other termination; `timeout` is truncation at the step limit. "
        "A timeout can still show a positive shaping return."
    )
    lines.append("")
    lines.append(
        f"Runtime: Python {sys.version.split()[0]}, numpy {np.__version__}, onnxruntime {ort.__version__}."
    )
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Evaluate tracked LunarLander ONNX pilots offline against a seeded uniform random "
            "baseline using identical environment resets."
        )
    )
    parser.add_argument(
        "--model",
        action="append",
        default=None,
        help=(
            "model id or comma-separated ids; tracked contenders live under models/contenders/. "
            f"Default: {DEFAULT_MODEL}. Optional 'ppo' requires a local export at "
            "models/ppo-LunarLander-v2/ppo-LunarLander-v2.onnx."
        ),
    )
    parser.add_argument(
        "--seeds",
        default=DEFAULT_SEEDS,
        help="inclusive seed range or list, e.g. '0-9' or '0,2,4' (default: 0-9)",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=None,
        help="optional Markdown output path; stdout is always written",
    )
    return parser


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        seeds = parse_seeds(args.seeds)
        names = []
        for raw in args.model or [DEFAULT_MODEL]:
            for name in raw.split(","):
                clean = name.strip()
                if clean and clean not in names:
                    names.append(clean)
        if not names:
            raise ValueError("at least one --model is required")
        paths = [(name, resolve_model(name)) for name in names]
    except ValueError as exc:
        parser.error(str(exc))

    np, ort, LunarLander = load_runtime()
    results = [
        evaluate_model(name, path, seeds, np, ort, LunarLander) for name, path in paths
    ]

    lines = [
        "# Offline pilot evaluation",
        "",
        f"- Command: `python3 tools/evaluate_pilots.py --model {','.join(names)} --seeds {args.seeds}`",
        f"- Seeds: {', '.join(str(seed) for seed in seeds)}",
        "- Environment: `LunarLander(render_mode=None)`, default gravity -10.0, discrete action space (4 actions)",
        "- Baseline action RNG: independent of the environment RNG; seeded with `1000 + seed`",
        "",
    ]
    for index, result in enumerate(results):
        if index:
            lines.append("---")
            lines.append("")
        lines.append(render_model(result, seeds, np, ort))
        lines.append("")
    report = "\n".join(lines).rstrip() + "\n"

    sys.stdout.write(report)
    if args.out is not None:
        out_path = args.out
        if not out_path.is_absolute():
            out_path = ROOT / out_path
        resolved = out_path.resolve()
        try:
            relative = resolved.relative_to(ROOT)
        except ValueError:
            relative = None
        if relative is not None and relative.parts and relative.parts[0] in {"_site", "build"}:
            parser.error("refusing to write evaluation output into generated _site/ or build/")
        resolved.parent.mkdir(parents=True, exist_ok=True)
        resolved.write_text(report, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
