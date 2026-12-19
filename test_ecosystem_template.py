"""The import template has to be usable as it stands, and obviously an example."""

import json
from pathlib import Path

from ecosystem import TOPICS

TEMPLATE = Path(__file__).resolve().parent / "docs" / "ecosystem_template.json"


def load() -> dict:
    return json.loads(TEMPLATE.read_text(encoding="utf-8"))


def test_the_template_matches_the_import_shape():
    body = load()

    assert set(body) == {"facts"}
    for fact in body["facts"]:
        assert set(fact) == {"topic", "title", "body", "source"}


def test_every_topic_has_an_entry():
    assert {fact["topic"] for fact in load()["facts"]} == set(TOPICS)


def test_every_entry_is_marked_as_an_example():
    """Nobody should paste this in and believe the machine knows the chain."""
    for fact in load()["facts"]:
        assert fact["title"].startswith("Example:"), fact
        assert fact["source"].startswith("EXAMPLE"), fact


def test_every_entry_would_pass_validation_once_replaced():
    from ecosystem import validate

    for fact in load()["facts"]:
        stored = validate(fact)
        assert stored.topic == fact["topic"]
