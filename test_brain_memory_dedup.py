from brain_memory_dedup import normalise,fingerprint,deduplicate
def test_unicode_whitespace_normalisation():
 assert normalise("  HELLO   World ")=="hello world"
def test_fingerprint_stable():
 assert fingerprint("Hello  World")==fingerprint(" hello world ")
def test_first_original_is_preserved():
 assert deduplicate([" नमस्कार ","नमस्कार","नवीन"])==[" नमस्कार ","नवीन"]
def test_empty_values_ignored():
 assert deduplicate(["","  ","fact"])==["fact"]
