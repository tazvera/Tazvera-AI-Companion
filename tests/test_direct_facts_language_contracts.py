from direct_facts import find, greeting, plain, spoken, unknown, who

def test_brand_spellings_and_unicode_are_normalized():
    assert plain("ताजवेरा")=="tazvera" and plain("ताझवेरा Wallet")=="tazvera wallet"

def test_marathi_words_override_selected_response_language():
    assert spoken("मला वॉलेटबद्दल सांगा","en")=="mr"

def test_greeting_respects_supported_language():
    assert greeting("hello!","en")==("Hello! How can I help you?","en")
    assert greeting("हाय","xx")[1]=="hi"

def test_non_greetings_return_none():
    assert greeting("hello wallet","en") is None and greeting("","en") is None

def test_identity_answer_is_fixed_and_marathi_aware():
    answer,lang=who("तू कोण आहेस?","en")
    assert lang=="mr" and "Tazvera AI Companion" in answer

def test_identity_match_rejects_long_or_unrelated_text():
    assert who("who are you "+"x"*80,"en") is None
    assert who("what is Tazvera","en") is None

def test_unknown_fact_is_limited_to_tazvera_questions():
    assert unknown("What is the weather?","en") is None
    assert unknown("What is Tazvera future?","en") is not None

def test_unknown_answer_uses_marathi_for_marathi_question():
    answer=unknown("Tazvera चेन कधी सुरू होईल?","en")
    assert answer is not None and "अंदाज" in answer

def test_forgotten_pin_returns_checked_help():
    entry=find("वॉलेटचा PIN विसरलो",[],"en")
    assert entry is not None and "PIN" in entry.body and "12 शब्द" in entry.body

def test_unmatched_question_returns_none():
    assert find("Tell me a joke",[],"en") is None

def test_question_length_limit_prevents_matching():
    assert find("Tazvera "+"x"*100,[],"en") is None
