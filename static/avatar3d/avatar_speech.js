/**
 * Play a viseme timeline against a clock.
 *
 * Pure on purpose — no imports, no timers of its own — so the mouth position
 * for any moment can be checked under node without a browser or audio device.
 */

export function mouthOpenAt(timeline, timeMs) {
  if (!Array.isArray(timeline) || timeline.length === 0) return 0.0;
  if (timeMs <= timeline[0].time_ms) return timeline[0].mouth_open || 0.0;

  for (let index = 0; index < timeline.length - 1; index += 1) {
    const current = timeline[index];
    const next = timeline[index + 1];
    if (timeMs < next.time_ms) {
      const span = next.time_ms - current.time_ms;
      if (span <= 0) return next.mouth_open || 0.0;
      const t = (timeMs - current.time_ms) / span;
      const from = current.mouth_open || 0.0;
      const to = next.mouth_open || 0.0;
      return from + (to - from) * t;   // smooth, so the jaw does not snap
    }
  }

  const last = timeline[timeline.length - 1];
  return last.mouth_open || 0.0;
}

export function durationMs(timeline) {
  if (!Array.isArray(timeline) || timeline.length === 0) return 0;
  return timeline[timeline.length - 1].time_ms + 40;
}

export function stateAt(timeline, timeMs, baseState) {
  const state = Object.assign({}, baseState || {});
  state.mouth_open = mouthOpenAt(timeline, timeMs);
  return state;
}

/**
 * Combine the face the camera sees with the mouth that is speaking.
 *
 * The camera is a poor judge of a mouth that is already talking, so when there
 * is a speech timeline the audio wins on mouth_open and the camera keeps the
 * eyes, brows and head.
 */
export function mergeFaceAndSpeech(faceState, speechMouthOpen) {
  const merged = Object.assign({}, faceState || {});
  if (typeof speechMouthOpen === "number" && Number.isFinite(speechMouthOpen)) {
    merged.mouth_open = Math.max(0, Math.min(1, speechMouthOpen));
  }
  return merged;
}
