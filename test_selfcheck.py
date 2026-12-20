"""One call that says what works, what does not, and what to do next."""

from fastapi.testclient import TestClient

from config import Settings
from main import create_app
from selfcheck import build_selfcheck


def api(**overrides) -> TestClient:
    return TestClient(create_app(Settings(knowledge_path="knowledge.json", **overrides)))


VISION_OFF = {"enabled": False, "can_describe": False, "model": None}
VOICE_OFF = {"speech_to_text": False, "text_to_speech": False}


def report(**overrides) -> dict:
    values = dict(
        model_name="none",
        memory_ready=False,
        vision=VISION_OFF,
        voice=VOICE_OFF,
        facts=0,
        events=0,
    )
    values.update(overrides)
    return build_selfcheck(**values)


def test_a_bare_machine_reports_everything_missing():
    body = report()

    assert body["complete"] is False
    assert body["working"] == []
    assert set(body["missing"]) == {
        "brain", "memory", "eyes_presence", "eyes_description",
        "ears", "mouth", "wallet", "what_it_knows",
    }
    assert len(body["next_steps"]) == 8


def test_a_finished_machine_reports_complete():
    body = report(
        model_name="qwen2.5:3b",
        memory_ready=True,
        vision={"enabled": True, "can_describe": True, "model": "llava"},
        voice={"speech_to_text": True, "text_to_speech": True},
        facts=3,
        events=2,
        wallet_ready=True,
    )

    assert body["complete"] is True
    assert body["missing"] == []
    assert body["next_steps"] == []
    assert "brain" in body["working"]


def test_each_missing_piece_carries_a_next_step():
    for check in report()["checks"]:
        if not check["works"]:
            assert check["fix"], f"{check['name']} is missing but says nothing to do"


def test_knowing_something_counts_even_without_a_brain():
    body = report(facts=1)

    assert "what_it_knows" in body["working"]
    assert "brain" in body["missing"]


def test_the_endpoint_answers_on_a_bare_machine():
    body = api().get("/selfcheck").json()

    assert body["complete"] is False
    assert "brain" in body["missing"]
    assert any("Ollama" in step for step in body["next_steps"])


# --- it must not recommend what the machine cannot hold ---------------------


def test_a_small_machine_is_not_told_to_download_a_vision_model():
    body = report(
        machine={
            "vision_model_fits": False,
            "recommended_text_model": "qwen2.5:0.5b",
            "notes": [],
        }
    )

    vision_check = [c for c in body["checks"] if c["name"] == "eyes_description"][0]
    assert "does not fit" in vision_check["fix"]
    assert "ollama pull llava" not in vision_check["fix"].lower()


def test_the_brain_advice_follows_the_machine():
    body = report(
        machine={
            "vision_model_fits": True,
            "recommended_text_model": "qwen2.5:0.5b",
            "notes": [],
        }
    )

    brain_check = [c for c in body["checks"] if c["name"] == "brain"][0]
    assert "qwen2.5:0.5b" in brain_check["fix"]


def test_without_a_machine_report_nothing_changes():
    body = report()

    vision_check = [c for c in body["checks"] if c["name"] == "eyes_description"][0]
    assert "VISION_MODEL" in vision_check["fix"]


def test_chain_knowledge_is_reported():
    body = report(
        ecosystem={"answered": 0, "total": 34},
    )

    check = [c for c in body["checks"] if c["name"] == "chain_knowledge"][0]
    assert check["works"] is False
    assert "0 of 34" in check["detail"]
    assert "/ecosystem/facts" in check["fix"]


def test_chain_knowledge_counts_as_working_when_every_question_is_covered():
    body = report(ecosystem={"answered": 34, "total": 34})

    assert "chain_knowledge" in body["working"]


def test_without_an_ecosystem_report_nothing_is_claimed():
    body = report()

    assert "chain_knowledge" not in [c["name"] for c in body["checks"]]


def test_the_self_check_reports_knowledge_coverage():
    body = report(
        facts=32,
        coverage={"answered": 60, "total": 60},
    )

    check = [c for c in body["checks"] if c["name"] == "knowledge_coverage"][0]
    assert check["works"] is True
    assert "60 of 60" in check["detail"]
