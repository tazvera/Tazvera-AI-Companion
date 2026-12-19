"""The voice guide must match what the code actually needs."""

from pathlib import Path

GUIDE = Path(__file__).resolve().parent / "docs" / "VOICE.md"


def test_the_guide_exists_and_names_the_settings():
    text = GUIDE.read_text(encoding="utf-8")

    for name in ("VOICE_ENABLED", "VOICE_MAX_BYTES", "VOICE_MAX_SECONDS"):
        assert name in text
    assert "/voice/transcribe" in text
    assert "/voice/speak" in text
    assert "/voice/status" in text


def test_the_guide_says_the_two_directions_are_separate():
    text = GUIDE.read_text(encoding="utf-8")

    assert "faster-whisper" in text
    assert "piper" in text
    assert "Either can work without the other." in text


def test_the_guide_says_what_it_will_never_do():
    text = GUIDE.read_text(encoding="utf-8")

    assert "Record in the background" in text
    assert "Keep the audio" in text
    assert "Install a model or a binary on its own" in text
