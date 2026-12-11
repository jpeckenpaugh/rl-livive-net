# Embed / INDEX control API

LunarLander exposes a small, side-effect-free hook for ticker/embed pages.

```js
await window.lunarLander.control.startDemo(); // flies the cabinet's own attract reel
window.lunarLander.control.getState();
window.lunarLander.control.stopDemo();
```

`startDemo()` waits up to 90 s for the Pyodide/Box2D simulator to report ready,
switches the cabinet to the title screen, and flies the existing attract-mode
loop with the first catalog pilot (the bundled PPO policy). It never injects
model files or new AI: it reuses `attractStartEpisode()` and the same ONNX
runtime as normal play.

`stopDemo()` freezes the reel on its current frame. The cabinet stays on the
title screen and the normal menu/attract behaviour resumes on the next real
keypress, pointer-down, or touch (that input also stops a running demo).

## Shape

```js
window.lunarLander = {
  version: "1.0.0",
  control: {
    getState(): State,          // sync, safe during boot
    startDemo(opts?): Promise<{ok, state, alreadyRunning?}>,
    stopDemo(reason?): {ok, wasActive, state},
  },
  // flat aliases: getState(), startDemo(), stopDemo()
}
```

`State`:

```js
{
  game: "lunarLander", version, screen, simReady, modelCount, paused,
  demoActive,                       // true after startDemo() until stopDemo()
  demo: { running, paused, demo, pilotId, episode, score, lastOutcome },
  solo: { running, mode, score, step },
  match: { mode, phase, round, totalRounds } | null,
}
```

## Events

Listen on `window` for `lunarLander:event`. Each event carries
`{ game: "lunarLander", type, at, ... }`:

| type | when | extra |
| --- | --- | --- |
| `demo:start` | API demo started | `pilotId` |
| `demo:stop` | API demo stopped | `reason` (`api` or `user-input`) |
| `match:start` | each attract episode begins | `mode`, `demo`, `pilotId`, `episode` |
| `score` | episode ends | `score`, `outcome`, `pilotId`, `episode`, `demo` |
| `win` / `lose` | episode ends | same payload as `score` |

Attract mode also emits `match:start`/`score`/`win`/`lose` outside an API demo;
filter on `detail.demo === true` when only INDEX-started demos matter.

## Tests

```sh
node --test tests/*.test.mjs
```

`tests/embed_api.test.mjs` covers the pure lifecycle contract
(`src/embed-core.js`).
