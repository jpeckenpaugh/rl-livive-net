/* Pure embed-hook contract shared by the browser wiring and its Node test.
 * No DOM or game imports here, so it can be exercised headlessly. */
export const LUNAR_EMBED_VERSION = "1.0.0";

export function createEmbedApi({ getState, start, stop, emit, version = LUNAR_EMBED_VERSION }) {
  let active = false;
  const api = {
    version,
    control: {
      getState() { return { ...getState(), demoActive: active }; },
      async startDemo(options = {}) {
        if (active) return { ok: true, alreadyRunning: true, state: api.control.getState() };
        const started = await start(options);
        active = true;
        emit("demo:start", { pilotId: (started && started.pilotId) || null });
        return { ok: true, state: api.control.getState() };
      },
      stopDemo(reason = "api") {
        const wasActive = active;
        active = false;
        stop(reason);
        if (wasActive) emit("demo:stop", { reason });
        return { ok: true, wasActive, state: api.control.getState() };
      },
    },
  };
  // Flat aliases keep the hook friendly for embedders that read .startDemo.
  api.getState = () => api.control.getState();
  api.startDemo = (options) => api.control.startDemo(options);
  api.stopDemo = (reason) => api.control.stopDemo(reason);
  return api;
}
