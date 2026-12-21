"""Part 61: the person can see the counts, and clear them."""

import checks_log
from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def client(tmp_path):
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    )


def test_clearing_empties_the_counts(tmp_path):
    checks_log.reset()
    checks_log.record(["Answer is too thin for a detailed question.", "Answer repeats itself instead of finishing."])

    body = client(tmp_path).delete("/selfcheck/checks").json()

    assert body["cleared"] == 2
    assert body["was"]["thin"] == 1
    assert checks_log.counts() == {}


def test_after_clearing_the_selfcheck_says_nothing_fired(tmp_path):
    checks_log.reset()
    checks_log.record(["Answer is too thin for a detailed question."])
    api = client(tmp_path)

    api.delete("/selfcheck/checks")
    body = api.get("/selfcheck").json()

    line = [c for c in body["checks"] if c["name"] == "self_checks"][0]
    assert "no check has fired" in line["detail"]
