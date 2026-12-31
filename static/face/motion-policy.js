/** Respect reduced-motion preferences and release browser/GPU resources. */
export function createMotionPolicy(environment = globalThis) {
  const media = typeof environment.matchMedia === "function"
    ? environment.matchMedia("(prefers-reduced-motion: reduce)")
    : null;
  let reduced = !!(media && media.matches);
  let disposed = false;
  let listenerErrors = 0;
  const listeners = new Set();

  const onChange = event => {
    if (disposed) return;
    const next = !!(event && event.matches);
    if (next === reduced) return;
    reduced = next;
    for (const listener of listeners) {
      try { listener(reduced); }
      catch (_) { listenerErrors += 1; }
    }
  };

  if (media) {
    if (typeof media.addEventListener === "function") media.addEventListener("change", onChange);
    else if (typeof media.addListener === "function") media.addListener(onChange);
  }

  function getDelta(raw) {
    if (disposed || reduced) return 0;
    const value = Number(raw);
    return Number.isFinite(value) ? Math.max(0, Math.min(0.05, value)) : 0;
  }

  function isReduced() { return reduced; }

  function subscribe(listener) {
    if (disposed || typeof listener !== "function") return () => {};
    listeners.add(listener);
    return () => listeners.delete(listener);
  }

  function dispose() {
    if (disposed) return;
    disposed = true;
    if (media) {
      if (typeof media.removeEventListener === "function") media.removeEventListener("change", onChange);
      else if (typeof media.removeListener === "function") media.removeListener(onChange);
    }
    listeners.clear();
  }

  return Object.freeze({ getDelta, isReduced, subscribe, dispose, get listenerErrors() { return listenerErrors; } });
}
