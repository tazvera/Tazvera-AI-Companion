from brain_response_contract import validate
def test_accepts_trimmed_text():
 r=validate("  नमस्कार  ")
 assert r.accepted and r.text=="नमस्कार"
def test_rejects_empty_and_non_text():
 assert validate("  ").reason=="empty_response"
 assert validate({"text":"hi"}).reason=="non_text_response"
def test_caps_without_accepting_long_output():
 r=validate("x"*9,5)
 assert not r.accepted and r.text=="xxxxx"
def test_rejects_nul_character():
 assert validate("a\\x00b").reason=="nul_character"
