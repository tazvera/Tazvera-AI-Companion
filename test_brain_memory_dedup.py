from brain_memory_dedup import normalise_memory, memory_fingerprint, deduplicate_memories

def test_unicode_and_whitespace_normalisation():
    assert normalise_memory("  HELLO   World ") == "hello world"

def test_fingerprint_stable_for_equivalent_text():
    assert memory_fingerprint("Hello  World") == memory_fingerprint(" hello world ")

def test_dedup_keeps_first_original():
    assert deduplicate_memories([" नमस्कार ", "नमस्कार", "नवीन"]) == [" नमस्कार ", "नवीन"]

def test_empty_values_ignored():
    assert deduplicate_memories(["", "  ", "fact"]) == ["fact"]
