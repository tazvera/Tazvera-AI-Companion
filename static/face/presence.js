/**
 * Tazvera human-presence runtime.
 * Applies small, bounded secondary motion after the GLTF mixer update.
 * It never reads camera or microphone data; inputs are explicit UI state.
 */
export function createHumanPresence(man, THREE, poseLayer = null) {
  const find = (pattern) => {
    let match = null;
    man.traverse((node) => {
      if (!match && node.isBone && pattern.test(node.name)) match = node;
    });
    return match;
  };
  const head = find(/head$/i);
  const neck = find(/neck/i);
  const spine = find(/spine|chest/i);
  const leftArm = find(/left.*upper.?arm|upper.?arm.*left|mixamorig:LeftArm|leftarm$|arm_l$/i);
  const rightArm = find(/right.*upper.?arm|upper.?arm.*right|mixamorig:RightArm|rightarm$|arm_r$/i);
  const state = { speaking: false, listening: false, energy: 0 };
  let elapsed = 0;
  let gesturePhase = 0;
  let disposed = false;
  const smooth = (a, b, amount) => a + (b - a) * amount;
  const clamp = (value, min, max) => Math.max(min, Math.min(max, value));

  function setState(next) {
    if (disposed || !next || typeof next !== "object") return;
    if (typeof next.speaking === "boolean") state.speaking = next.speaking;
    if (typeof next.listening === "boolean") state.listening = next.listening;
    if (Number.isFinite(next.energy)) state.energy = clamp(next.energy, 0, 1);
  }

  function update(deltaSeconds) {
    if (disposed) return;
    const dt = clamp(Number(deltaSeconds) || 0, 0, 0.05);
    elapsed += dt;
    const speech = state.speaking ? 1 : 0;
    const breath = Math.sin(elapsed * 1.05) * 0.012;
    const sway = Math.sin(elapsed * 0.43) * 0.018;
    const nod = state.listening ? Math.sin(elapsed * 2.1) * 0.018 : 0;
    const gestureTarget = speech * (0.18 + state.energy * 0.42);
    gesturePhase = smooth(gesturePhase, gestureTarget, 1 - Math.exp(-dt * 3.2));

    // These are intentionally restrained secondary motions, not a replacement
    // for the authored animation clips. The mixer is updated before this method.
    // Head rotation is owned by gaze.js so gaze and listening nods compose.
    if (neck) { const offset = Math.sin(elapsed * 0.31) * 0.0015; if (poseLayer) { poseLayer.addChannel('presence',neck,'z',offset,1,2); poseLayer.addChannel('presence',neck,'x',nod*.35,1,2); } else { neck.rotation.z += offset; neck.rotation.x += nod*.35; } }
    if (spine) { const offset = sway * 0.08; const breathOffset = breath * 0.4; if (poseLayer) { poseLayer.addChannel('presence',spine,'z',offset,1,2); poseLayer.addChannel('presence',spine,'x',breathOffset,1,2); } else { spine.rotation.z += offset; spine.rotation.x += breathOffset; } }
    if (leftArm) { const offset = gesturePhase * Math.sin(elapsed * 2.4) * 0.045; if (poseLayer) poseLayer.addChannel('presence',leftArm,'z',offset,1,2); else leftArm.rotation.z += offset; }
    if (rightArm) { const offset = -gesturePhase * Math.sin(elapsed * 2.4 + 0.35) * 0.045; if (poseLayer) poseLayer.addChannel('presence',rightArm,'z',offset,1,2); else rightArm.rotation.z += offset; }
  }

  function dispose() {
    if (disposed) return;
    disposed = true;
    state.speaking = false; state.listening = false; state.energy = 0;
    gesturePhase = 0;
    if (poseLayer) poseLayer.removeChannel('presence');
  }
  return Object.freeze({ update, setState, dispose, get disposed() { return disposed; } });
}
