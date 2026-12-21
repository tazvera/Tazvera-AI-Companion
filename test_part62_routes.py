"""Part 62: one place lists every route and what it does."""

from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def client(tmp_path):
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    )


def test_the_list_matches_the_app(tmp_path):
    api = client(tmp_path)
    body = api.get("/routes").json()

    real = {
        (route.path, tuple(sorted(m for m in route.methods if m != "HEAD")))
        for route in api.app.routes
        if getattr(route, "path", "").startswith("/") and getattr(route, "methods", None)
    }

    listed = {(item["path"], tuple(item["methods"])) for item in body["routes"]}
    assert listed == real, "a route is missing from the list, or listed twice"
    assert body["count"] == len(real)


def test_every_route_is_classified(tmp_path):
    body = client(tmp_path).get("/routes").json()

    assert all(item["kind"] in ("read", "write", "page") for item in body["routes"])
    assert sum(body["kinds"].values()) == body["count"]


def test_the_list_says_nothing_leaves_the_machine(tmp_path):
    body = client(tmp_path).get("/routes").json()

    assert body["routes"]
    assert all(item["leaves_the_machine"] is False for item in body["routes"])
    assert "moves money" in body["note"]
