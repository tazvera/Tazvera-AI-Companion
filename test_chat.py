

def test_a_long_memory_does_not_crowd_out_the_persona():
    """The persona must survive even when everything else is large."""
    from fastapi.testclient import TestClient

    from config import Settings
    from main import create_app

    class Recorder:
        name = "recorder"

        def __init__(self):
            self.contexts = []

        def generate(self, message, language, context=""):
            self.contexts.append(context)
            return "ठीक आहे भाई, मी ऐकतो आहे."

    provider = Recorder()
    api = TestClient(
        create_app(Settings(knowledge_path="knowledge.json", context_budget_chars=400), provider=provider)
    )

    api.post("/chat", json={"message": "मला पुण्याबद्दल सांग, थोडक्यात."})

    context = provider.contexts[0]
    assert "Tazvera" in context, "the persona has to survive the budget"
    # The persona alone is longer than this budget, so it is kept whole and
    # everything else is dropped: the model still knows who it is.
    assert len(context) < 900, "the rest is dropped rather than piled on"
    assert "[Facts]" not in context, "facts do not fit in this budget"
