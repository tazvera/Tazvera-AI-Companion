"""Run the yardstick and say how many questions got the checked answer.

No model is used: a question the checked answers miss counts as missed.
    python scripts/brain_score.py
"""

import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient  # noqa: E402

from brain_questions import questions  # noqa: E402
from config import Settings  # noqa: E402
from main import create_app  # noqa: E402


def score() -> tuple[int, int, list[str]]:
    missed, asked = [], questions()
    with tempfile.TemporaryDirectory() as folder:
        os.environ["KHATA_PATH"] = str(Path(folder) / "khata.json")
        client = None
        for n, (question, language, mark) in enumerate(asked):
            if n % 40 == 0:  # a fresh app, so the rate limit does not count as a miss
                client = TestClient(
                    create_app(Settings(ai_provider="local", ai_model="none", ai_base_url="http://127.0.0.1:9",
                                        knowledge_path=str(Path(folder) / "k.json"))),
                    raise_server_exceptions=False,
                )
            reply = client.post("/chat", json={"message": question, "language": language})
            text = reply.json().get("reply", "") if reply.status_code == 200 else ""
            if mark.lower() not in text.lower():
                missed.append(question)
    return len(asked) - len(missed), len(asked), missed


if __name__ == "__main__":
    right, total, missed = score()
    print(f"{right} / {total}")
    print("\n".join(missed))
