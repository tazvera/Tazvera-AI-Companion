from pathlib import Path

ROOT = Path(__file__).resolve().parent


def test_saathi_uses_consistent_responsive_emerald_design_tokens():
    css = (ROOT / "saathi" / "style.css").read_text(encoding="utf-8")
    for token in ("--surface-raised:", "--accent:", "--action:", "--page-width:"):
        assert token in css
    assert "height:100dvh" in css
    assert "@media (max-width:480px)" in css


def test_saathi_controls_have_keyboard_focus_and_touch_targets():
    css = (ROOT / "saathi" / "style.css").read_text(encoding="utf-8")
    assert "button:focus-visible" in css
    assert "min-height:42px" in css
    assert "touch-action:manipulation" in css


def test_saathi_respects_reduced_motion_and_safe_area():
    css = (ROOT / "saathi" / "style.css").read_text(encoding="utf-8")
    assert "prefers-reduced-motion:reduce" in css
    assert "env(safe-area-inset-bottom)" in css
