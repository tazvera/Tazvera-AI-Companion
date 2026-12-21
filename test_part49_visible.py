"""Part 49: the self-check says which checks have fired."""

import checks_log
from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def client(tmp_path):
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    )


def test_the_line_is_there_even_with_nothing_counted(tmp_path):
    checks_log.reset()

    body = client(tmp_path).get("/selfcheck").json()
    check = [c for c in body["checks"] if c["name"] == "self_checks"][0]

    assert "no check has fired" in check["detail"]


def test_a_fired_check_is_named(tmp_path):
    checks_log.reset()
    checks_log.record(["Answer is too thin for a detailed question."])

    body = client(tmp_path).get("/selfcheck").json()
    check = [c for c in body["checks"] if c["name"] == "self_checks"][0]

    assert "thin 1" in check["detail"]
