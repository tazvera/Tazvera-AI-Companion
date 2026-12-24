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
        "मेरा पैसा भेजा पर नहीं हुआ, कैसे भेजें?",
        "बिटकॉइन क्या है?",
    ],
)
def test_other_questions_go_to_the_model(tmp_path, question):
    assert ask(tmp_path, question)["reply"].startswith("मॉडल")


def test_an_english_question_gets_the_english_fact(tmp_path):
    client = TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json")), provider=Model())
    )
    body = client.post(
        "/chat", json={"message": "When do the TZV locks open?", "language": "en"}
    ).json()

    assert "31 January 2027" in body["reply"]
