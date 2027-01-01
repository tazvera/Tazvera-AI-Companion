"""A clear Tazvera question is answered by the checked fact, not by a model."""

import pytest
from fastapi.testclient import TestClient

from config import Settings
from main import create_app


class Model:
    name = "model"

    def generate(self, message, language, context=""):
        return "मॉडल का जवाब, दो तीन शब्दों से थोड़ा लंबा।"


def ask(tmp_path, text):
    client = TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json")), provider=Model())
    )
    return client.post("/chat", json={"message": text, "language": "hi"}).json()


@pytest.mark.parametrize(
    "question, expected",
    [
        ("TZV क्या है?", "0x4cC2d29b65E6a2cd788a144a81e5e99bd892dE73"),
        ("TZV कहाँ खरीदें?", "presale"),
        ("TZV लॉक कब खुलेंगे?", "31 जनवरी 2027"),
        ("वॉलेट कैसे बनाएँ?", "12 शब्द"),
        ("पैसा कैसे भेजें?", "PIN"),
        ("Tazvera चेन क्या है?", "prototype"),
        ("चेन कब चालू होगी?", "तारीख तय नहीं"),
    ],
)
def test_the_checked_fact_is_the_answer(tmp_path, question, expected):
    body = ask(tmp_path, question)

    assert expected in body["reply"]
    assert body["sources"]


@pytest.mark.parametrize(
    "question",
    [
        "आज मौसम कैसा है?",
        "बिटकॉइन क्या है?",
    ],
)
def test_other_questions_go_to_the_model(tmp_path, question):
    assert ask(tmp_path, question)["reply"].startswith("मॉडल")


def test_a_send_failure_question_is_answered_from_the_checked_facts(tmp_path):
    """PR 623: a two-part question is answered from the fact bodies, not the model."""
    body = ask(tmp_path, "मेरा पैसा भेजा पर नहीं हुआ, कैसे भेजें?")

    assert "मॉडल" not in body["reply"][:5]
    assert body["reply"]
    assert body["sources"]


def test_an_english_question_gets_the_english_fact(tmp_path):
    client = TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json")), provider=Model())
    )
    body = client.post(
        "/chat", json={"message": "When do the TZV locks open?", "language": "en"}
    ).json()

    assert "31 January 2027" in body["reply"]


@pytest.mark.parametrize(
    "question, expected",
    [
        ("TZV म्हणजे काय?", "Tazvera चे टोकन"),
        ("मी TZV कसे खरेदी करू?", "presale नाही"),
        ("ताज़वेरा वॉलेट क्या है?", "सेल्फ़-कस्टडी"),
        ("ताज़वेरा चेन किस पर चलती है?", "prototype"),
    ],
)
def test_the_questions_from_the_owners_photos(tmp_path, question, expected):
    body = ask(tmp_path, question)

    assert expected in body["reply"]
    assert body["status"] == "ok"


def test_a_greeting_has_a_fixed_reply():
    import direct_facts

    assert "नमस्ते" in direct_facts.greeting("hi", "hi")[0]
    assert direct_facts.greeting("hi there, send money", "hi") is None


def test_an_unknown_tazvera_question_is_not_guessed():
    import direct_facts

    assert "अंदाज़ा नहीं" in direct_facts.unknown("Tazvera का दाम कितना होगा?", "hi")
    assert direct_facts.unknown("आज मौसम कैसा है?", "hi") is None


@pytest.mark.parametrize("question", ["Who made you?", "तुम कौन हो?", "तू कोण आहेस?"])
def test_it_says_who_it_is(question):
    import direct_facts

    assert "Tazvera" in direct_facts.who(question, "hi")[0]


@pytest.mark.parametrize(
    "question, expected",
    [
        ("वॉलेट का PIN भूल गया", "नया PIN"),
        ("मेरे 12 शब्द खो गए", "वापस नहीं"),
        ("वॉलेटचा PIN विसरलो", "नवीन PIN"),
    ],
)
def test_someone_in_trouble_gets_the_checked_answer(tmp_path, question, expected):
    assert expected in ask(tmp_path, question)["reply"]


@pytest.mark.parametrize(
    "question, expected",
    [
        ("tzv kya hai", "8118"),
        ("Tazvera किसने बनाया?", "दत्तू"),
        ("क्या Tazvera का ऑडिट हुआ है?", "ऑडिट"),
        ("कोई मेरे 12 शब्द माँग रहा है", "ठग"),
        ("TZT क्या है?", "टेस्ट"),
    ],
)
def test_gaps_found_by_the_hundred_questions(tmp_path, question, expected):
    assert expected in ask(tmp_path, question)["reply"]
