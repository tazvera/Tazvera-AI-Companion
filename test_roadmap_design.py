from pathlib import Path

ROADMAP = Path(__file__).resolve().parent / "docs" / "roadmap.html"


def test_roadmap_uses_local_font_fallbacks_and_emerald_brand_tokens():
    body = ROADMAP.read_text(encoding="utf-8")
    assert "--bg: #07130f" in body
    assert "--accent: #65e6a0" in body
    assert "fonts.googleapis.com" not in body


def test_roadmap_has_mobile_keyboard_and_reduced_motion_support():
    body = ROADMAP.read_text(encoding="utf-8")
    assert "@media (max-width: 380px)" in body
    assert ":focus-visible" in body
    assert "prefers-reduced-motion: reduce" in body


def test_roadmap_has_a_print_friendly_document_mode():
    body = ROADMAP.read_text(encoding="utf-8")
    assert "@media print" in body
    assert ".lang { display:block !important; }" in body
