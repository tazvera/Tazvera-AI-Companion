"""Part 46: which checks fire, counted, with nothing of the message in them."""

import checks_log
from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def test_the_kind_is_read_from_the_issue():
    assert checks_log.kind("Answer repeats itself instead of finishing.") == "repetition"
    assert checks_log.kind("Answer is too thin for a detailed question.") == "thin"
    assert checks_log.kind("Answer claims certainty although no fact was given; say it is uncertain.") == "certainty_without_fact"
    assert checks_log.kind("something new") == "other"


def test_counting_keeps_no_words_from_the_message():
    checks_log.reset()
    checks_log.record(["Answer repeats itself instead of finishing."])

    recorded = checks_log.counts()
    assert recorded == {"repetition": 1}
    assert all("Answer" not in key for key in recorded)


def test_a_real_chat_moves_the_counter(tmp_path):
    checks_log.reset()

    class Looper:
        name = "looper"

        def generate(self, message, language, context=""):
            return "फी चेनवर ठरते आणि बदलते " * 6

    api = TestClient(
        create_app(
            Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False),
            provider=Looper(),
        )
    )
    api.post("/chat", json={"message": "व्यवहाराची फी कशी ठरते हे सांगा", "language": "mr"})

    assert checks_log.counts().get("repetition", 0) >= 1
