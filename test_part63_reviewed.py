"""Part 63: the route list cannot grow without somebody saying what the new one is."""

from fastapi.testclient import TestClient

from config import Settings
from main import create_app
from route_map import REVIEWED, unreviewed


def client(tmp_path):
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    )


def test_every_route_has_been_reviewed(tmp_path):
    missing = unreviewed(client(tmp_path).app.routes)

    assert missing == [], f"new route(s) need a decision: {missing}"


def test_a_new_route_is_reported_as_unreviewed():
    class New:
        path = "/something-new"
        methods = {"GET"}

    assert unreviewed([New()]) == [{"path": "/something-new", "method": "GET"}]


def test_the_review_list_is_not_empty():
    assert len(REVIEWED) > 50
