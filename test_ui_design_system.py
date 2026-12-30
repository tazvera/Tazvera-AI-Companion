from pathlib import Path

DESIGN = Path(__file__).resolve().parent / "docs" / "UI-DESIGN-SYSTEM.md"


def test_shared_ui_design_system_documents_the_brand_palette_and_layout():
    body = DESIGN.read_text(encoding="utf-8")
    for token in ("#07130F", "#0D1D16", "#65E6A0", "#F09A52"):
        assert token in body
    assert "Responsive breakpoints" in body
    assert "Component architecture" in body


def test_shared_ui_design_system_includes_accessibility_and_privacy_rules():
    body = DESIGN.read_text(encoding="utf-8")
    assert "prefers-reduced-motion" in body
    assert "aria-live" in body
    assert "textContent" in body
    assert "third-party font" in body
