/* Cross-page events for embedders (INDEX). A single CustomEvent name keeps the
 * integration surface tiny: listen for "lunarLander:event" on window. */
export const GAME_EVENT_NAME = "lunarLander:event";

export function emitGameEvent(type, detail = {}) {
  const payload = { game: "lunarLander", type, at: Date.now(), ...detail };
  if (
    typeof window !== "undefined"
    && typeof window.dispatchEvent === "function"
    && typeof CustomEvent === "function"
  ) {
    window.dispatchEvent(new CustomEvent(GAME_EVENT_NAME, { detail: payload }));
  }
  return payload;
}
