from pathlib import Path

PAGE = Path(__file__).resolve().parent / "saathi" / "index.html"


def test_saathi_chat_has_semantic_heading_and_named_composer():
    html = PAGE.read_text(encoding="utf-8")
    assert "<h1>Tazvera साथी</h1>" in html
    assert '<form id="f" aria-label="संदेश भेजें">' in html
    assert 'aria-label="आपका संदेश"' in html


def test_saathi_conversation_announces_new_messages_accessibly():
    html = PAGE.read_text(encoding="utf-8")
    assert 'role="log"' in html
    assert 'aria-live="polite"' in html
    assert 'aria-relevant="additions text"' in html


def test_saathi_privacy_notice_is_associated_with_the_message_field():
    html = PAGE.read_text(encoding="utf-8")
    assert 'id="privacy-note"' in html
    assert 'aria-describedby="privacy-note"' in html
