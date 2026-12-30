/**
 * Deterministic pose layer for avatar secondary motion.
 *
 * Animation mixers own the animated pose. Controllers submit bounded offsets
 * to this layer; offsets are applied relative to a snapshot captured after the
 * mixer update and are never accumulated across rendered frames.
 */
const clamp = (value, min, max) => Math.max(min, Math.min(max, value));
const finite = value => Number.isFinite(value) ? value : 0;
const AXES = ["x", "y", "z"];

export function createPoseLayer(root, options = {}) {
  if (!root || typeof root.traverse !== "function") {
    throw new TypeError("pose layer requires a traversable root");
  }
  const maxOffset = Number.isFinite(options.maxOffset)
    ? clamp(Math.abs(options.maxOffset), 0.001, Math.PI)
    : 0.35;
  const bones = new Map();
  let frame = 0;
  let disposed = false;

  root.traverse(node => {
    if (!node || !node.isBone || !node.rotation) return;
    const key = node.uuid || node.name;
    if (key == null || bones.has(key)) return;
    bones.set(key, {
      node,
      base: { x: finite(node.rotation.x), y: finite(node.rotation.y), z: finite(node.rotation.z) },
      offsets: { x: 0, y: 0, z: 0 }
    });
  });

  function getEntry(bone) {
    if (disposed) return null;
    const key = typeof bone === "string" ? bone : bone && (bone.uuid || bone.name);
    return key == null ? null : bones.get(key) || null;
  }

  function beginFrame() {
    if (disposed) return false;
    frame += 1;
    for (const entry of bones.values()) {
      entry.base.x = finite(entry.node.rotation.x);
      entry.base.y = finite(entry.node.rotation.y);
      entry.base.z = finite(entry.node.rotation.z);
      entry.offsets.x = entry.offsets.y = entry.offsets.z = 0;
    }
    return true;
  }

  function add(bone, axis, amount) {
    const entry = getEntry(bone);
    if (!entry || !AXES.includes(axis)) return false;
    const delta = finite(amount);
    entry.offsets[axis] = clamp(entry.offsets[axis] + delta, -maxOffset, maxOffset);
    return true;
  }

  function set(bone, axis, amount) {
    const entry = getEntry(bone);
    if (!entry || !AXES.includes(axis)) return false;
    entry.offsets[axis] = clamp(finite(amount), -maxOffset, maxOffset);
    return true;
  }

  function apply() {
    if (disposed) return false;
    for (const entry of bones.values()) {
      for (const axis of AXES) {
        entry.node.rotation[axis] = entry.base[axis] + entry.offsets[axis];
      }
    }
    return true;
  }

  function reset() {
    if (disposed) return false;
    for (const entry of bones.values()) {
      entry.offsets.x = entry.offsets.y = entry.offsets.z = 0;
      for (const axis of AXES) entry.node.rotation[axis] = entry.base[axis];
    }
    return true;
  }

  function dispose() {
    if (disposed) return;
    reset();
    disposed = true;
    bones.clear();
  }

  return Object.freeze({
    beginFrame, add, set, apply, reset, dispose,
    get frame() { return frame; },
    get size() { return bones.size; },
    get disposed() { return disposed; }
  });
}
