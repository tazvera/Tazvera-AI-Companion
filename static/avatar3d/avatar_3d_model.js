/**
 * Loads a real .glb / .vrm avatar from this machine and drives it.
 *
 * three.js and GLTFLoader are vendored in static/avatar3d/vendor/ and resolved
 * through an import map, so nothing is fetched from a CDN. The model itself
 * comes from static/avatar3d/models/ — and if it is not there, the page says so
 * instead of showing an empty canvas.
 */

import * as THREE from "three";
import { GLTFLoader } from "/static/avatar3d/vendor/GLTFLoader.js";
import { MODEL_PATH, MODEL_PATHS, MODEL_MISSING_MESSAGE, mapStateToModel } from "/static/avatar3d/avatar_3d_mapping.js";

const HEAD_BONE = /head/i;

function findMorphNames(root) {
  const names = new Set();
  root.traverse(function (child) {
    if (child.isMesh && child.morphTargetDictionary) {
      Object.keys(child.morphTargetDictionary).forEach(function (name) {
        names.add(name);
      });
    }
  });
  return Array.from(names);
}

function findHeadBone(root) {
  let found = null;
  root.traverse(function (child) {
    if (!found && child.isBone && HEAD_BONE.test(child.name)) found = child;
  });
  return found;
}

export async function modelExists(url) {
  try {
    const response = await fetch(url, { method: "HEAD" });
    return response.ok;
  } catch (_error) {
    return false;
  }
}

/**
 * Load the avatar. Resolves to a handle with apply(state), or to a result
 * saying why there is no model — never to a silently empty scene.
 */
export async function loadAvatarModel(options) {
  const settings = options || {};
  const onStatus = typeof settings.onStatus === "function" ? settings.onStatus : function () {};
  let url = settings.url || null;

  if (!url) {
    const candidates = Array.isArray(MODEL_PATHS) ? MODEL_PATHS : [MODEL_PATH];
    for (const candidate of candidates) {
      if (await modelExists(candidate)) { url = candidate; break; }
    }
  }

  if (!url) {
    onStatus(MODEL_MISSING_MESSAGE, "warning");
    return { status: "missing", message: MODEL_MISSING_MESSAGE };
  }

  const loader = new GLTFLoader();
  const gltf = await loader.loadAsync(url);
  const root = gltf.scene;
  const morphNames = findMorphNames(root);
  const headBone = findHeadBone(root);

  if (settings.target) {
    settings.target.appendChild(root);
  }

  const camera = new THREE.PerspectiveCamera(30, 1, 0.1, 20);
  camera.position.set(0, 1.55, 0.9);
  camera.lookAt(0, 1.5, 0);

  return {
    status: "loaded",
    scene: root,
    camera: camera,
    morphNames: morphNames,
    hasHeadBone: Boolean(headBone),
    apply: function (state) {
      const mapped = mapStateToModel(state, morphNames);

      root.traverse(function (child) {
        if (!child.isMesh || !child.morphTargetDictionary) return;
        const dictionary = child.morphTargetDictionary;
        Object.keys(mapped.morphTargets).forEach(function (name) {
          const index = dictionary[name];
          if (typeof index === "number" && child.morphTargetInfluences) {
            child.morphTargetInfluences[index] = mapped.morphTargets[name];
          }
        });
      });

      if (headBone) {
        headBone.rotation.y = mapped.head.yaw * 0.6;
        headBone.rotation.x = mapped.head.pitch * 0.4;
      }

      return mapped;
    }
  };
}
