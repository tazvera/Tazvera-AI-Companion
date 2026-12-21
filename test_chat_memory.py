from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def memory_settings(tmp_path, **overrides) -> Settings:
    defaults = {
        "memory_enabled": True,
        "memory_encryption_key": Fernet.generate_key().decode(),
        "memory_db_path": str(tmp_path / "chat.db"),
    }
    defaults.update(overrides)
    return Settings(**defaults)


def test_a_turn_is_not_stored_unless_asked(tmp_path):
    client = TestClient(create_app(memory_settings(tmp_path)))

    body = client.post("/chat", json={"message": "माझं नाव दत्तू आहे आणि मी नाशिकमध्ये राहतो."}).json()

    assert body["memory_saved"] is False
    assert client.get("/memory").json() == []


def test_a_turn_is_stored_when_remember_is_true(tmp_path):
    client = TestClient(create_app(memory_settings(tmp_path)))

    body = client.post(
        "/chat", json={"message": "माझं नाव दत्तू आहे आणि मी नाशिकमध्ये राहतो.", "remember": True, "consent": True}
    ).json()

    assert body["memory_saved"] is True
    stored = client.get("/memory").json()
    assert [entry["content"] for entry in stored] == ["माझं नाव दत्तू आहे आणि मी नाशिकमध्ये राहतो."]
    assert stored[0]["category"] == "conversation"


def test_the_stored_language_follows_the_detection(tmp_path):
    client = TestClient(create_app(memory_settings(tmp_path)))
    client.post("/chat", json={"message": "माझं नाव दत्तू आहे आणि मी नाशिकमध्ये राहतो.", "remember": True, "consent": True})

    assert client.get("/memory").json()[0]["language"] == "mr"


def test_remember_is_harmless_when_memory_is_disabled(tmp_path):
    client = TestClient(create_app(Settings(memory_enabled=False)))

    body = client.post(
        "/chat", json={"message": "नमस्कार", "remember": True, "consent": True}
    ).json()

    assert body["memory_saved"] is False
    assert body["reply"]


def test_a_wrong_key_still_answers_and_still_writes(tmp_path):
    """A wrong key cannot decrypt old rows, but writing a new row needs no
    decryption: the save succeeds and the reply is returned. Reading the old
    rows is what fails, loudly, on the memory endpoint."""
    first = create_app(memory_settings(tmp_path))
    TestClient(first).post("/chat", json={"message": "जुनी नोंद अशी आहे की मी नाशिकमध्ये राहतो.", "remember": True, "consent": True})

    other = create_app(
        Settings(
            memory_enabled=True,
            memory_encryption_key=Fernet.generate_key().decode(),
            memory_db_path=str(tmp_path / "chat.db"),
        )
    )
    client = TestClient(other)
    # A greeting is deliberately not stored (part 11), so this uses a sentence
    # that carries something.
    body = client.post(
        "/chat",
        json={"message": "मी नाशिकमध्ये राहतो आणि माझं नाव दत्तू आहे.", "remember": True, "consent": True},
    ).json()

    assert body["reply"]
    assert body["memory_saved"] is True

    listing = client.get("/memory")
    assert listing.status_code == 500
    assert "cannot be decrypted" in listing.json()["detail"]


def test_remember_does_not_store_an_empty_message(tmp_path):
    client = TestClient(create_app(memory_settings(tmp_path)))

    body = client.post("/chat", json={"message": "   ", "remember": True, "consent": True}).json()

    assert body["status"] == "empty_message"
    assert body["memory_saved"] is False
    assert client.get("/memory").json() == []


def test_the_chat_page_can_ask_to_remember():
    page = TestClient(create_app(Settings())).get("/ui").text

    assert 'id="remember"' in page
    assert "remember" in page
