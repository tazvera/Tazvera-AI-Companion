from brain_response_contract import validate_response

def test_accepts_trimmed_text():
    result = validate_response("  नमस्कार  ")
    assert result.accepted and result.text == "नमस्कार"

def test_rejects_empty_and_non_text():
    assert validate_response("  ").reason == "empty_response"
    assert validate_response({"text":"hi"}).reason == "non_text_response"

def test_caps_long_output_without_claiming_acceptance():
    result = validate_response("x" * 9, max_chars=5)
    assert not result.accepted and result.reason == "response_too_long"
    assert result.text == "xxxxx"

def test_rejects_nul():
    assert validate_response("a\x00b").reason == "nul_character"
