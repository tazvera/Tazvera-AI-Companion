"""Part 6: Devanagari endings are matched, not missed."""

from memory_retrieval import _matches, _stem

MUST_MATCH = [
    ("ट्रांझॅक्शनची", {"ट्रांझॅक्शन"}),
    ("पाण्यात", {"पाणी"}),
    ("रुपये", {"रुपया"}),
    ("शहरात", {"शहर"}),
    ("कामाचे", {"काम"}),
    ("देशों", {"देश"}),
]

MUST_NOT_MATCH = [
    ("काम", {"काळ"}),
    ("पाणी", {"पाऊस"}),
    ("शहर", {"शेत"}),
]


def test_the_endings_that_used_to_be_missed_now_match():
    for token, document in MUST_MATCH:
        assert _matches(token, document), (token, document)


def test_different_words_still_do_not_match():
    for token, document in MUST_NOT_MATCH:
        assert not _matches(token, document), (token, document)


def test_a_short_word_is_never_guessed():
    assert not _matches("घ", {"घर"})


def test_a_gender_pair_matches_on_purpose():
    """मुलगा and मुलगी share a stem; retrieving both is a help, not a mistake."""
    assert _matches("मुलगा", {"मुलगी"})


def test_the_stem_keeps_the_meaning():
    assert _stem("ट्रांझॅक्शनची") == "ट्रांझॅक्शन"
    assert _stem("कामाचे") == "काम"
