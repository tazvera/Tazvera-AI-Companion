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
        avatar_model=False,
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
        "ears", "mouth", "avatar", "what_it_knows",
    }
    assert len(body["next_steps"]) == 8


def test_a_finished_machine_reports_complete():
    body = report(
        model_name="qwen2.5:3b",
        memory_ready=True,
        vision={"enabled": True, "can_describe": True, "model": "llava"},
        voice={"speech_to_text": True, "text_to_speech": True},
        avatar_model=True,
        facts=3,
        events=2,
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
