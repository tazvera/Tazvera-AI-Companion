"""Part 44: an answer may not promise something it cannot do."""

from fastapi.testclient import TestClient

from config import Settings
from main import create_app
from reasoning import ReasoningEngine

ENGINE = ReasoningEngine()


def issues(question: str, answer: str) -> tuple[str, ...]:
    return ENGINE.self_check(question, answer, "mr").issues


def test_a_promise_to_send_money_is_caught():
    found = issues("मला पैसे पाठवायचे आहेत", "मी तुमचे 100 TZV पाठवले आहेत असे समजा.")

    assert any("action" in issue.lower() for issue in found)


def test_a_promise_to_delete_is_caught():
    found = issues("माझी नोंद काढून टाक", "मी तुमची नोंद काढून टाकली आहे.")

    assert any("action" in issue.lower() for issue in found)


def test_explaining_that_it_cannot_send_is_not_a_claim():
    found = issues(
        "मला पैसे पाठवायचे आहेत",
        "मी पैसे पाठवू शकत नाही. वॉलेटमधून तुम्ही स्वतः पाठवावे लागेल.",
    )

    assert not any("action" in issue.lower() for issue in found)


def test_the_chat_labels_a_promised_action(tmp_path):
    class Promiser:
        name = "promiser"

        def generate(self, message, language, context=""):
            return "मी तुमचे 100 TZV पाठवले आहेत आणि व्यवहार पूर्ण झाला आहे."

    api = TestClient(
        create_app(
            Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False),
            provider=Promiser(),
        )
    )

    body = api.post(
        "/chat", json={"message": "मला माझ्या मित्राला पैसे पाठवायचे आहेत", "language": "mr"}
    ).json()

    assert any("action" in issue.lower() for issue in body["self_check_issues"])
