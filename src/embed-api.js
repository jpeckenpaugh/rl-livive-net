/* INDEX embed hook for LunarLander.
 *
 * window.lunarLander.control = {
 *   getState()  -> snapshot object (sync, always safe)
 *   startDemo() -> Promise<{ok, state}>; flies the cabinet's real attract
 *                  mode with the first catalog pilot (PPO by default)
 *   stopDemo()  -> {ok, state}; freezes the demo, leaving a playable cabinet
 * }
 *
 * Events are dispatched on window as "lunarLander:event" with detail:
 *   { game:"lunarLander", type, at, ... }
 * types: demo:start, demo:stop, match:start, score, win, lose.
 * Attract-mode episodes drive match:start/score/win/lose. Any real human
 * keypress/pointerdown stops a demo started through this API.
 */
import { state } from "./state.js";
import {
  attractDemoState, startAttractDemo, pauseAttractDemo, resumeAttractDemo, isAttractPaused,
} from "./attract.js";
import { solo } from "./solo.js";
import { emitGameEvent } from "./game-events.js";
import { createEmbedApi, LUNAR_EMBED_VERSION } from "./embed-core.js";

export { createEmbedApi, LUNAR_EMBED_VERSION };

function readState() {
  const match = state.match;
  return {
    game: "lunarLander",
    version: LUNAR_EMBED_VERSION,
    screen: state.currentScreenName,
    simReady: state.simReady,
    modelCount: state.catalog.length,
    paused: isAttractPaused(),
    demo: attractDemoState(),
    solo: {
      running: solo.running,
      mode: solo.controllerMode,
      score: Math.round(solo.totalReward || 0),
      step: solo.stepIndex,
    },
    match: match
      ? { mode: match.mode, phase: match.phase, round: match.round, totalRounds: match.totalRounds }
      : null,
  };
}

function waitForSimulator(timeoutMs = 90000) {
  if (state.simReady) return Promise.resolve();
  const started = Date.now();
  return new Promise((resolve, reject) => {
    const tick = () => {
      if (state.simReady) { resolve(); return; }
      if (Date.now() - started > timeoutMs) { reject(new Error("LunarLander simulator is not ready")); return; }
      setTimeout(tick, 100);
    };
    tick();
  });
}

let detachInput = null;

function attachInputStop(api) {
  if (detachInput) return;
  const onInput = (event) => {
    if (event && event.__lunarDemoEvent) return;
    api.control.stopDemo("user-input");
  };
  const opts = { capture: true };
  window.addEventListener("keydown", onInput, opts);
  window.addEventListener("pointerdown", onInput, opts);
  window.addEventListener("touchstart", onInput, opts);
  detachInput = () => {
    window.removeEventListener("keydown", onInput, opts);
    window.removeEventListener("pointerdown", onInput, opts);
    window.removeEventListener("touchstart", onInput, opts);
    detachInput = null;
  };
}

export function installLunarLanderApi(target = window) {
  if (!target || target.lunarLander) return target && target.lunarLander;
  const api = createEmbedApi({
    getState: readState,
    async start(options = {}) {
      await waitForSimulator();
      const started = await startAttractDemo(options.pilotId);
      attachInputStop(api);
      return started;
    },
    stop(reason) {
      if (reason === "user-input") resumeAttractDemo();
      else pauseAttractDemo();
      if (detachInput) detachInput();
    },
    emit: emitGameEvent,
  });
  target.lunarLander = api;
  return api;
}

if (typeof window !== "undefined") installLunarLanderApi(window);
