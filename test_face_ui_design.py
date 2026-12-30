from pathlib import Path

CSS = Path(__file__).resolve().parent / "static" / "face" / "ui.css"


def test_face_ui_has_visible_keyboard_focus_for_all_primary_controls():
    css = CSS.read_text(encoding="utf-8")
    assert "#faceBtn:focus-visible" in css
    assert "#f textarea:focus-visible" in css
    assert ".msg .acts button:focus-visible" in css


def test_face_ui_handles_small_and_landscape_mobile_viewports():
    css = CSS.read_text(encoding="utf-8")
    assert "@media (max-width: 420px)" in css
    assert "@media (max-height: 520px) and (orientation: landscape)" in css
    assert "env(safe-area-inset-bottom)" in css


def test_face_ui_respects_reduced_motion():
    css = CSS.read_text(encoding="utf-8")
    assert "@media (prefers-reduced-motion: reduce)" in css
    assert "animation-duration: .01ms" in css
