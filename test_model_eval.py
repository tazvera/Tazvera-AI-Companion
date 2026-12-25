"""Model eval report: dataset coverage only — never starts a live model from HTTP."""

from fastapi.testclient import TestClient

from config import Settings
from main import create_app
from training.evaluate_local import dataset_inventory, load_cases


def client() -> TestClient:
    return TestClient(create_app(Settings(knowledge_path="knowledge.json")))


def test_dataset_inventory_matches_loaded_cases():
    report = dataset_inventory()
    cases = load_cases()
    assert report["mode"] == "dataset_only"
    assert report["cases"] == len(cases)
    assert report["cases"] >= 40
    assert set(report["by_language"]) == {"mr", "hi", "en"}
    assert "refusal" in report["by_kind"]
    assert report["live_available_via"] == "cli"
    assert "Nothing is downloaded" in report["note"]


def test_model_eval_endpoint_is_dataset_only():
    response = client().get("/model/eval")
    assert response.status_code == 200
    body = response.json()
    assert body["mode"] == "dataset_only"
    assert body["cases"] >= 40
    assert "cli" in body["live_available_via"]
    # Must not look like a scored live run
    assert "counts" not in body or body.get("mode") == "dataset_only"
    assert "pass" not in body.get("counts", {})


def test_model_eval_lists_case_ids():
    body = client().get("/model/eval").json()
    assert isinstance(body["case_ids"], list)
    assert len(body["case_ids"]) == body["cases"]
    assert len(set(body["case_ids"])) == body["cases"]
