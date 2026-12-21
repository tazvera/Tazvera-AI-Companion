"""Part 29: the safety line is never dropped for space."""

from context_budget import GUARANTEED, fit_context


def test_the_safety_line_is_guaranteed():
    assert "safety" in GUARANTEED


def test_a_tiny_budget_keeps_the_safety_line():
    result = fit_context(
        {
            "persona": "[Persona]\nभाऊसारखा बोल.",
            "safety": "[Rules] Never invent a number.",
            "facts": "फी चेनवर ठरते",
        },
        budget=40,
    )

    assert "safety" in result.kept
    assert "Never invent a number" in result.text
    assert "facts" in result.dropped


def test_the_chat_always_carries_the_rules(tmp_path):
    from fastapi.testclient import TestClient

    from config import Settings
    from main import create_app

    class Recorder:
        name = "recorder"

        def __init__(self):
            self.contexts = []

        def generate(self, message, language, context=""):
            self.contexts.append(context)
            return "ठीक आहे."

    provider = Recorder()
    api = TestClient(
        create_app(
            Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False),
            provider=provider,
        )
    )

    api.post("/chat", json={"message": "मला मदत हवी आहे आणि माझं नाव दत्तू आहे"})

    assert any("[Rules]" in context for context in provider.contexts)
