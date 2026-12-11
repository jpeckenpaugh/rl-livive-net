/* Contract test for the INDEX embed hook's pure core.
 *
 * Run: node --test tests/embed_api.test.mjs
 */
import { test } from "node:test";
import assert from "node:assert/strict";
import { createEmbedApi } from "../src/embed-core.js";

function makeApi(overrides = {}) {
  const calls = { starts: 0, stops: [], events: [] };
  const api = createEmbedApi({
    getState: () => ({ game: "lunarLander", simReady: true, screen: "attract" }),
    start: async () => { calls.starts += 1; return { pilotId: "ppo" }; },
    stop: (reason) => { calls.stops.push(reason); },
    emit: (type, detail) => { calls.events.push({ type, detail }); },
    ...overrides,
  });
  return { api, calls };
}

test("getState always reports the demo lifecycle flag", () => {
  const { api } = makeApi();
  assert.equal(api.control.getState().demoActive, false);
  assert.equal(api.getState().simReady, true);
});

test("startDemo starts once, is idempotent, and emits demo:start", async () => {
  const { api, calls } = makeApi();
  const result = await api.control.startDemo();
  assert.equal(result.ok, true);
  assert.equal(calls.starts, 1);
  assert.equal(api.control.getState().demoActive, true);
  assert.deepEqual(calls.events.map((e) => e.type), ["demo:start"]);

  const again = await api.control.startDemo();
  assert.equal(again.alreadyRunning, true);
  assert.equal(calls.starts, 1);
});

test("stopDemo stops once, is safe when idle, and emits demo:stop", async () => {
  const { api, calls } = makeApi();
  await api.control.startDemo();
  const result = api.control.stopDemo();
  assert.equal(result.wasActive, true);
  assert.deepEqual(calls.stops, ["api"]);
  assert.equal(api.control.getState().demoActive, false);
  assert.deepEqual(calls.events.map((e) => e.type), ["demo:start", "demo:stop"]);

  const idle = api.control.stopDemo();
  assert.equal(idle.wasActive, false);
  assert.equal(calls.stops.length, 2);
  assert.equal(calls.events.length, 2);
});

test("a failed start does not mark the demo active", async () => {
  const { api } = makeApi({ start: async () => { throw new Error("not ready"); } });
  await assert.rejects(() => api.control.startDemo(), /not ready/);
  assert.equal(api.control.getState().demoActive, false);
});

test("user-input stop is forwarded as the reason", async () => {
  const { api, calls } = makeApi();
  await api.control.startDemo();
  api.control.stopDemo("user-input");
  assert.deepEqual(calls.stops, ["user-input"]);
  assert.equal(calls.events.at(-1).detail.reason, "user-input");
});
