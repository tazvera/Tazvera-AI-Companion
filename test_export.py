"""The user can take their own data with them."""

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def memory_app(tmp_path):
    return create_app(
        Settings(
            memory_enabled=True,
            memory_encryption_key=Fernet.generate_key().decode(),
            memory_db_path=str(tmp_path / "mem.db"),
            knowledge_path=str(tmp_path / "knowledge.json"),
            ecosystem_seed=False,
        )
    )


def test_an_empty_install_exports_empty_lists(tmp_path):
    body = TestClient(memory_app(tmp_path)).get("/export").json()

    assert body["memories"] == []
    assert body["events"] == []
    assert body["facts"] == []
    assert body["counts"] == {"memories": 0, "events": 0, "facts": 0}


def test_everything_stored_is_in_the_export(tmp_path):
    api = TestClient(memory_app(tmp_path))
    api.post(
        "/memory",
        json={"content": "मला मराठी आवडते", "category": "preference", "user_consent": True},
    )
    api.post("/events", json={"summary": "आज पाऊस पडला होता.", "user_consent": True})
    api.post("/knowledge", json={"title": "पुणे", "body": "पुणे महाराष्ट्रात आहे.", "source": "विश्वकोश"})

    body = api.get("/export").json()

    assert body["counts"] == {"memories": 1, "events": 1, "facts": 1}
    assert body["memories"][0]["content"] == "मला मराठी आवडते"
    assert body["facts"][0]["source"] == "विश्वकोश"
    assert "exported_at" in body


def test_the_export_needs_the_client_key(tmp_path):
    locked = TestClient(
        create_app(
            Settings(
                client_api_key="s3cret",
                knowledge_path=str(tmp_path / "k.json"),
                ecosystem_seed=False,
            )
        )
    )

    assert locked.get("/export").status_code == 401


def test_exporting_does_not_delete_anything(tmp_path):
    api = TestClient(memory_app(tmp_path))
    api.post("/knowledge", json={"title": "पुणे", "body": "पुणे महाराष्ट्रात आहे."})

    api.get("/export")

    assert api.get("/knowledge").json()["count"] == 1
