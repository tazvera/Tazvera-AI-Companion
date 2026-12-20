"""The chain question set is measured against the stored facts."""

from fastapi.testclient import TestClient

from config import Settings
from ecosystem_eval import load_questions, run
from main import create_app


class Fact:
    def __init__(self, title: str):
        self.title = title


def test_an_empty_store_answers_nothing():
    questions = [{"topic": "fees", "language": "en", "question": "What is the fee?"}]

    report = run(questions, lambda q, limit=1: []).to_dict()

    assert report["answered"] == 0
    assert report["missing"] == 1
    assert report["coverage_percent"] == 0.0


def test_a_matching_sourced_fact_counts():
    questions = [{"topic": "fees", "language": "en", "question": "What is the fee?"}]

    report = run(questions, lambda q, limit=1: [Fact("fees: Transaction fee")]).to_dict()

    assert report["answered"] == 1
    assert report["questions"][0]["matched_title"] == "fees: Transaction fee"


def test_a_fact_from_another_topic_does_not_count():
    questions = [{"topic": "security", "language": "en", "question": "Who can see my key?"}]

    report = run(questions, lambda q, limit=1: [Fact("fees: Transaction fee")]).to_dict()

    assert report["answered"] == 0, "a fee note is not an answer about keys"


def test_the_report_breaks_down_by_topic():
    questions = [
        {"topic": "fees", "language": "en", "question": "fee?"},
        {"topic": "fees", "language": "mr", "question": "फी?"},
        {"topic": "wallet", "language": "en", "question": "wallet?"},
    ]

    report = run(questions, lambda q, limit=1: [Fact("fees: fee")]).to_dict()

    assert report["by_topic"]["fees"] == {"answered": 2, "missing": 0}
    assert report["by_topic"]["wallet"] == {"answered": 0, "missing": 1}


def test_the_shipped_question_file_loads():
    questions = load_questions(
        __import__("pathlib").Path(__file__).resolve().parent
        / "training"
        / "ecosystem_questions.jsonl"
    )

    assert len(questions) >= 30


def test_a_fresh_install_already_knows_the_chain(tmp_path):
    """The facts ship with the project, so a new store is not an empty one."""
    client = TestClient(create_app(Settings(knowledge_path=str(tmp_path / "k.json"))))

    body = client.get("/ecosystem/eval").json()

    assert body["total"] >= 30
    assert body["answered"] == body["total"]
    assert body["coverage_percent"] == 100.0


def test_seeding_can_be_switched_off(tmp_path):
    client = TestClient(
        create_app(
            Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False)
        )
    )

    body = client.get("/ecosystem/eval").json()

    assert body["answered"] == 0


def test_the_evaluation_covers_chain_and_wallet(tmp_path):
    client = TestClient(create_app(Settings(knowledge_path=str(tmp_path / "k.json"))))

    everything = client.get("/ecosystem/eval").json()
    chain = client.get("/ecosystem/eval?set=chain").json()
    wallet = client.get("/ecosystem/eval?set=wallet").json()

    assert everything["total"] == chain["total"] + wallet["total"]
    assert chain["total"] >= 30
    assert wallet["total"] >= 20


def test_an_unknown_set_is_refused(tmp_path):
    client = TestClient(create_app(Settings(knowledge_path=str(tmp_path / "k.json"))))

    response = client.get("/ecosystem/eval?set=everything")

    assert response.status_code == 422
