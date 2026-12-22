"""Part 100: the key lives on the device, and never in a URL."""

import re

from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def page(tmp_path) -> str:
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    ).get("/ui").text


def test_the_key_is_read_from_the_device(tmp_path):
    text = page(tmp_path)

    assert 'localStorage.getItem("tzv_key")' in text


def test_the_key_travels_in_a_header(tmp_path):
    text = page(tmp_path)

    assert "X-Tazvera-Key" in text


def test_no_url_carries_the_key(tmp_path):
    text = page(tmp_path)

    # A key in a query string ends up in history, logs and referrers.
    for pattern in (r"\?[^\"']*key=", r"&key=", r"key=\s*encodeURIComponent"):
        assert not re.search(pattern, text), pattern


def test_a_key_in_the_query_string_does_not_authenticate(tmp_path):
    from cryptography.fernet import Fernet

    api = TestClient(
        create_app(
            Settings(
                knowledge_path=str(tmp_path / "k.json"),
                ecosystem_seed=False,
                client_api_key="secret-key",
                memory_enabled=True,
                memory_encryption_key=Fernet.generate_key().decode(),
                memory_db_path=str(tmp_path / "memory.db"),
            )
        )
    )

    without = api.get("/memory")
    in_query = api.get("/memory?key=secret-key")
    in_header = api.get("/memory", headers={"X-Tazvera-Key": "secret-key"})

    assert without.status_code in (401, 403)
    assert in_query.status_code in (401, 403), "a key in the URL must not open the door"
    assert in_header.status_code == 200


def test_the_key_box_does_not_write_the_url(tmp_path):
    text = page(tmp_path)

    assert "history.replaceState" not in text or "key=" not in text
