"""Regression tests for the one-screen full-body companion and streaming chat."""

from pathlib import Path

from fastapi.testclient import TestClient

from config import Settings
from main import create_app


ROOT = Path(__file__).resolve().parent


def page() -> str:
    return TestClient(
        create_app(Settings(ecosystem_seed=False))
    ).get("/ui").text


def test_sse_client_splits_real_event_boundaries():
    body = page()
    assert 'streamed.split("\\n\\n")' in body


def test_fallback_chat_keeps_the_configured_client_key():
    body = page()
    fallback = body.split("function askTheOldWay(text)", 1)[1]
    assert 'headers: apiHeaders({ "Content-Type": "application/json" })' in fallback


def test_face_canvas_does_not_paint_an_opaque_background_when_embedded():
    source = (ROOT / "static" / "robot2050" / "robot_face.js").read_text(encoding="utf-8")
    assert "this.embedded = document.body.classList.contains(\"embedded\")" in source
    assert "if (!this.embedded)" in source


def test_embedded_face_uses_the_app_background_and_full_height():
    html = (ROOT / "static" / "robot2050" / "index.html").read_text(encoding="utf-8")
    assert "body.embedded { background: transparent" in html
    assert "body.embedded .shell { height: 100%" in html
    assert "body.embedded .card { height: 100%" in html


def test_face_mode_reserves_space_for_chat_without_a_minimum_height_overflow():
    body = page()
    assert "body.face-mode #log { min-height: 0; }" in body
