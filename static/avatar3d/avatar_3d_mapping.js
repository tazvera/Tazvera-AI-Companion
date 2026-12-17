/**
 * Pure mapping from the avatar state to model controls.
 *
 * No imports on purpose: this file is loaded by the page and also by the test
 * suite under node, so the arithmetic can be checked without a browser.
 */

export const MODEL_PATH = "/static/avatar3d/models/avatar.glb";

// VRoid Studio exports .vrm, which is glTF underneath, so both names are
// tried in turn. The page says what it looked for rather than failing quietly.
export const MODEL_PATHS = [
  "/static/avatar3d/models/avatar.glb",
  "/static/avatar3d/models/avatar.vrm",
];

const ARKIT_FOR_BROW_UP = ["browInnerUp", "browOuterUpLeft", "browOuterUpRight"];
const ARKIT_FOR_BROW_DOWN = ["browDownLeft", "browDownRight"];

// VRoid Studio (and most VRM avatars) use their own names instead of ARKit's.
// Both are written when both exist, so one mapping serves either model.
const VROID_FOR_BLINK = ["Fcl_EYE_Close", "Fcl_EYE_Close_L", "Fcl_EYE_Close_R"];
const VROID_FOR_MOUTH = "Fcl_MTH_A";
const VROID_FOR_BROW_UP = "Fcl_BRW_Fun";
const VROID_FOR_BROW_DOWN = "Fcl_BRW_Angry";

function clamp(value, low, high, fallback) {
  const number = Number(value);
  if (value === undefined || value === null || !Number.isFinite(number)) {
    return fallback === undefined ? low : fallback;
  }
  return Math.max(low, Math.min(high, number));
}

function present(names) {
  return new Set(Array.isArray(names) ? names : []);
}

/**
 * Turn one avatar state into morph-target weights and head angles.
 *
 * `available` is the list of morph target names the loaded model actually has;
 * anything it does not have is simply left out, so a model without eyebrow
 * targets still works.
 */
export function mapStateToModel(state, available) {
  const source = state || {};
  const has = present(available);
  const weights = {};

  const blink = clamp(source.eye_blink, 0, 1);
  const mouth = clamp(source.mouth_open, 0, 1);
  const brow = clamp(source.brow_raise, -1, 1);
  const gazeX = clamp(source.eye_gaze_x, -1, 1);
  const gazeY = clamp(source.eye_gaze_y, -1, 1);

  function set(name, value) {
    if (has.has(name)) weights[name] = value;
  }

  set("eyeBlinkLeft", blink);
  set("eyeBlinkRight", blink);
  set("jawOpen", mouth);

  VROID_FOR_BLINK.forEach(function (name) { set(name, blink); });
  set(VROID_FOR_MOUTH, mouth);

  if (brow >= 0) {
    ARKIT_FOR_BROW_UP.forEach(function (name) { set(name, brow); });
    set(VROID_FOR_BROW_UP, brow);
  } else {
    ARKIT_FOR_BROW_DOWN.forEach(function (name) { set(name, -brow); });
    set(VROID_FOR_BROW_DOWN, -brow);
  }

  // Looking right moves the left iris out and the right iris in.
  set("eyeLookOutLeft", Math.max(0, gazeX));
  set("eyeLookInLeft", Math.max(0, -gazeX));
  set("eyeLookInRight", Math.max(0, gazeX));
  set("eyeLookOutRight", Math.max(0, -gazeX));

  set("eyeLookUpLeft", Math.max(0, -gazeY));
  set("eyeLookUpRight", Math.max(0, -gazeY));
  set("eyeLookDownLeft", Math.max(0, gazeY));
  set("eyeLookDownRight", Math.max(0, gazeY));

  return {
    morphTargets: weights,
    head: {
      yaw: clamp(source.head_yaw, -1, 1, 0),
      pitch: clamp(source.head_pitch, -1, 1, 0)
    }
  };
}

export const MODEL_MISSING_MESSAGE =
  "No 3D model yet. Put avatar.glb or avatar.vrm in static/avatar3d/models/ — see models/README.md.";
