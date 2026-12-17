"""The 3D model loader: local three.js, local .glb, and no silent blank page.

Written before the loader exists.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from config import Settings
from main import create_app

STATIC = Path(__file__).resolve().parent / "static" / "avatar3d"
MODEL_PATH = "/static/avatar3d/models/avatar.glb"


def client() -> TestClient:
    return TestClient(create_app(Settings()))


# --- vendored renderer -----------------------------------------------------


def test_three_is_vendored_and_served_locally():
    response = client().get("/static/avatar3d/vendor/three.module.js")

    assert response.status_code == 200
    assert len(response.content) > 100_000


def test_the_gltf_loader_is_vendored_and_served_locally():
    response = client().get("/static/avatar3d/vendor/GLTFLoader.js")

    assert response.status_code == 200
    assert "GLTFLoader" in response.text


def test_the_page_uses_an_import_map_for_the_local_build():
    body = (STATIC / "index.html").read_text(encoding="utf-8")

    assert 'type="importmap"' in body
    assert '"/static/avatar3d/vendor/three.module.js"' in body


def test_no_cdn_anywhere_in_the_avatar3d_page():
    for name in ("index.html", "avatar_3d_engine.js", "avatar_3d_model.js",
                 "avatar_3d_mapping.js"):
        path = STATIC / name
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        for needle in ("http://", "https://", "unpkg", "jsdelivr", "cdn."):
            assert needle not in text, f"{needle} found in {name}"


# --- the model loader ------------------------------------------------------


def test_the_loader_points_at_the_models_folder():
    mapping = (STATIC / "avatar_3d_mapping.js").read_text(encoding="utf-8")
    loader = (STATIC / "avatar_3d_model.js").read_text(encoding="utf-8")

    assert MODEL_PATH in mapping
    assert "MODEL_PATH" in loader, "the loader must import the path, not repeat it"


def test_a_missing_model_is_reported_honestly():
    mapping = (STATIC / "avatar_3d_mapping.js").read_text(encoding="utf-8")
    loader = (STATIC / "avatar_3d_model.js").read_text(encoding="utf-8")

    assert "no 3d model" in mapping.lower()
    assert "models/README.md" in mapping
    assert "MODEL_MISSING_MESSAGE" in loader


def test_the_models_folder_documents_where_to_put_the_file():
    readme = STATIC / "models" / "README.md"
    text = readme.read_text(encoding="utf-8")

    assert "avatar.glb" in text
    assert "Ready Player Me" in text
    assert "VRoid" in text


def test_the_page_shows_the_loader_status():
    body = (STATIC / "index.html").read_text(encoding="utf-8")

    assert "avatar-3d-model" in body
    assert "model-status" in body


# --- mapping (pure, so it can run under node) ------------------------------


def test_the_mapping_module_is_pure():
    body = (STATIC / "avatar_3d_mapping.js").read_text(encoding="utf-8")

    assert "import " not in body, "the mapping module must stay importable by node"


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_state_becomes_morph_weights_and_bone_angles():
    script = """
import { mapStateToModel } from './static/avatar3d/avatar_3d_mapping.js';

const targets = [
  'eyeBlinkLeft', 'eyeBlinkRight', 'jawOpen', 'browInnerUp',
  'eyeLookInLeft', 'eyeLookOutLeft'
];
const state = {
  eye_gaze_x: 0.5, eye_gaze_y: -0.25, eye_blink: 1.0,
  mouth_open: 0.6, brow_raise: 0.4, head_yaw: 0.3, head_pitch: -0.2
};
const out = mapStateToModel(state, targets);
console.log(JSON.stringify(out));
"""
    result = subprocess.run(
        ["node", "--input-type=module", "-e", script],
        capture_output=True, text=True, cwd=str(Path(__file__).resolve().parent),
    )
    assert result.returncode == 0, result.stderr
    out = json.loads(result.stdout)

    assert out["morphTargets"]["eyeBlinkLeft"] == pytest.approx(1.0)
    assert out["morphTargets"]["eyeBlinkRight"] == pytest.approx(1.0)
    assert out["morphTargets"]["jawOpen"] == pytest.approx(0.6)
    assert out["morphTargets"]["browInnerUp"] == pytest.approx(0.4)
    assert out["morphTargets"]["eyeLookOutLeft"] > 0
    assert out["head"]["yaw"] == pytest.approx(0.3)
    assert out["head"]["pitch"] == pytest.approx(-0.2)


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_missing_targets_are_simply_absent():
    script = """
import { mapStateToModel } from './static/avatar3d/avatar_3d_mapping.js';
const out = mapStateToModel({ eye_blink: 1.0, mouth_open: 0.5 }, ['jawOpen']);
console.log(JSON.stringify(out));
"""
    result = subprocess.run(
        ["node", "--input-type=module", "-e", script],
        capture_output=True, text=True, cwd=str(Path(__file__).resolve().parent),
    )
    assert result.returncode == 0, result.stderr
    out = json.loads(result.stdout)

    assert out["morphTargets"] == {"jawOpen": pytest.approx(0.5)}


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_absurd_values_are_clamped():
    script = """
import { mapStateToModel } from './static/avatar3d/avatar_3d_mapping.js';
const out = mapStateToModel({ eye_blink: 9, mouth_open: -4, head_yaw: 99 }, ['eyeBlinkLeft','jawOpen']);
console.log(JSON.stringify(out));
"""
    result = subprocess.run(
        ["node", "--input-type=module", "-e", script],
        capture_output=True, text=True, cwd=str(Path(__file__).resolve().parent),
    )
    assert result.returncode == 0, result.stderr
    out = json.loads(result.stdout)

    assert out["morphTargets"]["eyeBlinkLeft"] == 1.0
    assert out["morphTargets"]["jawOpen"] == 0.0
    assert -1.0 <= out["head"]["yaw"] <= 1.0


def test_a_loaded_model_replaces_the_procedural_head():
    body = (STATIC / "index.html").read_text(encoding="utf-8")

    assert 'id="procedural-card"' in body
    assert 'stand_in.style.display = "none"' in body


def test_the_loader_accepts_a_vrm_as_well_as_a_glb():
    mapping = (STATIC / "avatar_3d_mapping.js").read_text(encoding="utf-8")
    loader = (STATIC / "avatar_3d_model.js").read_text(encoding="utf-8")

    assert "/static/avatar3d/models/avatar.vrm" in mapping
    assert "for (const candidate of candidates)" in loader
    assert "avatar.glb or avatar.vrm" in mapping


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_vroid_morph_names_are_driven_too():
    """A VRoid export names its shapes Fcl_*, not the ARKit names."""
    script = """
import { mapStateToModel } from './static/avatar3d/avatar_3d_mapping.js';
const names = ['Fcl_EYE_Close', 'Fcl_EYE_Close_L', 'Fcl_EYE_Close_R',
               'Fcl_MTH_A', 'Fcl_BRW_Fun', 'Fcl_BRW_Angry'];
console.log(JSON.stringify({
  blink: mapStateToModel({ eye_blink: 1 }, names),
  mouth: mapStateToModel({ mouth_open: 0.8 }, names),
  browUp: mapStateToModel({ brow_raise: 0.5 }, names),
  browDown: mapStateToModel({ brow_raise: -0.5 }, names)
}));
"""
    result = subprocess.run(
        ["node", "--input-type=module", "-e", script],
        capture_output=True, text=True, cwd=str(Path(__file__).resolve().parent),
    )
    assert result.returncode == 0, result.stderr
    out = json.loads(result.stdout)

    assert out["blink"]["morphTargets"]["Fcl_EYE_Close"] == 1.0
    assert out["blink"]["morphTargets"]["Fcl_EYE_Close_L"] == 1.0
    assert out["mouth"]["morphTargets"]["Fcl_MTH_A"] == pytest.approx(0.8)
    assert out["browUp"]["morphTargets"]["Fcl_BRW_Fun"] == pytest.approx(0.5)
    assert out["browDown"]["morphTargets"]["Fcl_BRW_Angry"] == pytest.approx(0.5)


def test_a_committed_model_is_not_expected():
    ignore = (Path(__file__).resolve().parent / ".gitignore").read_text(encoding="utf-8")

    assert "static/avatar3d/models/*.vrm" in ignore
