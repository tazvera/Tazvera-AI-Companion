/**
 * Strict, allocation-bounded validation for messages that drive avatar speech.
 * The renderer consumes only normalized timestamps and normalized viseme data.
 */
const MAX_FRAMES = 2400;
const MAX_TIME_MS = 10 * 60 * 1000;
const MAX_VALUE = 1;
const clamp = n => Math.max(0, Math.min(MAX_VALUE, n));
const finiteNumber = value =>
  value === null || value === undefined ||
  typeof value === "boolean" ||
  (typeof value === "string" && !value.trim())
    ? null
    : Number.isFinite(Number(value)) ? Number(value) : null;

export function normalizeVisemeFrames(input, options = {}) {
  if (!Array.isArray(input)) return [];
  const limit = Number.isInteger(options.maxFrames)
    ? Math.max(0, Math.min(MAX_FRAMES, options.maxFrames))
    : MAX_FRAMES;
  const result = [];
  for (let i = 0; i < input.length && result.length < limit; i += 1) {
    const frame = input[i];
    if (!frame || typeof frame !== "object" || Array.isArray(frame)) continue;
    const rawTime = finiteNumber(frame.time_ms ?? frame.time ?? frame.t);
    if (rawTime === null || rawTime < 0 || rawTime > MAX_TIME_MS) continue;
    const rawValue = finiteNumber(frame.value ?? frame.weight ?? frame.v);
    if (rawValue === null) continue;
    const name = typeof frame.viseme === "string" ? frame.viseme.trim().slice(0, 32) : "";
    result.push(Object.freeze({
      time_ms: rawTime,
      mouth_open: clamp(rawValue),
      viseme: name
    }));
  }
  result.sort((a, b) => a.time_ms - b.time_ms);
  return result;
}

export function normalizeAudioClock(value) {
  const time = finiteNumber(value);
  if (time === null) return null;
  return Math.max(0, Math.min(MAX_TIME_MS, time));
}

export function isTrustedAvatarMessage(event, parentWindow, origin) {
  return !!event &&
    event.source === parentWindow &&
    typeof origin === "string" &&
    event.origin === origin &&
    !!event.data &&
    typeof event.data === "object" &&
    !Array.isArray(event.data) &&
    typeof event.data.type === "string";
}

export const VISeme_LIMITS = Object.freeze({
  maxFrames: MAX_FRAMES,
  maxTimeMs: MAX_TIME_MS,
  maxValue: MAX_VALUE
});
