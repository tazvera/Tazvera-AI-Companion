"""The status page must mention the endpoints that exist."""

from pathlib import Path

STATUS = Path(__file__).resolve().parent / "docs" / "STATUS.md"


def test_the_status_page_names_the_newer_endpoints():
    text = STATUS.read_text(encoding="utf-8")

    for endpoint in (
        "/selfcheck",
        "/machine",
        "/vision/describe",
        "/voice/status",
        "/knowledge",
        "/events",
        "/export",
    ):
        assert endpoint in text, f"{endpoint} exists but the status page does not say so"


def test_the_status_page_says_what_still_needs_a_download():
    text = STATUS.read_text(encoding="utf-8")

    assert "VISION_MODEL" in text or "vision model" in text.lower()
    assert "Piper" in text or "piper" in text
