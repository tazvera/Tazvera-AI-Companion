import pytest
from asking import only_asking

@pytest.mark.parametrize("message",["What is a wallet?","How does Tazvera Chain work?","क्या है Tazvera Wallet?","यह सुरक्षित है?","म्हणजे काय?","कसे काम करते?"])
def test_explanatory_questions_are_questions(message):
    assert only_asking(message) is True

@pytest.mark.parametrize("message",["How do I send money?","Can you send money for me?","Please sync wallet","पैसे पाठवा","हे करून दे","क्या है, भेज दो"])
def test_action_language_overrides_question_words(message):
    assert only_asking(message) is False

@pytest.mark.parametrize("message",["",None,"hello","wallet","send","कृपया मदत"])
def test_non_questions_are_not_questions(message):
    assert only_asking(message) is False

def test_sync_command_is_not_mistaken_for_plain_question():
    assert only_asking("How to sync wallet?") is False
    assert only_asking("How to understand syncing?") is True

def test_precedence_is_independent_of_word_order():
    assert only_asking("भेजो, क्या है?") is False
    assert only_asking("क्या है, भेजो") is False
