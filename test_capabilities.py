from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def client(**settings) -> TestClient:
    settings.setdefault("ecosystem_seed", False)  # counts are about this test
    return TestClient(create_app(Settings(**settings)))


def test_the_snapshot_names_every_layer():
    body = client().get("/capabilities").json()

    for layer in ("brain", "memory", "voice", "vision", "chain", "limits"):
        assert layer in body


def test_nothing_is_claimed_when_nothing_is_configured():
    body = client().get("/capabilities").json()

    assert body["brain"]["connected"] is False
    assert body["memory"]["enabled"] is False
    assert body["memory"]["ready"] is False
    assert body["voice"]["enabled"] is False
    assert body["vision"]["enabled"] is False


def test_memory_is_ready_only_with_a_key_and_startup_refuses_without_one():
    from cryptography.fernet import Fernet

    from memory import MemoryKeyError

    with_key = client(
        memory_enabled=True, memory_encryption_key=Fernet.generate_key().decode()
    ).get("/capabilities").json()
    assert with_key["memory"]["ready"] is True

    # Enabling memory without a key is a misconfiguration, and the app says so
    # at startup rather than pretending memory works.
    import pytest

    with pytest.raises(MemoryKeyError):
        client(memory_enabled=True)


def test_the_limits_are_reported_as_configured():
    body = client(rate_limit_requests=7, rate_limit_window_seconds=30).get(
        "/capabilities"
    ).json()

    assert body["limits"]["rate_limit_requests"] == 7
    assert body["limits"]["rate_limit_window_seconds"] == 30


def test_a_local_provider_is_reported_as_connected():
    body = client(ai_provider="local", ai_model="qwen2.5:0.5b").get(
        "/capabilities"
    ).json()

    assert body["brain"]["connected"] is True
    assert body["brain"]["model"] == "qwen2.5:0.5b"


def test_the_avatar_section_names_the_accepted_files():
    body = client().get("/capabilities").json()

    assert body["avatar"]["accepted_names"] == ["avatar.glb", "avatar.vrm"]


def test_a_missing_model_is_reported_as_missing():
    body = client().get("/capabilities").json()

    assert body["avatar"]["model_present"] is False
    assert body["avatar"]["model_file"] is None


def test_a_present_model_is_reported_with_its_name(tmp_path, monkeypatch):
    import capabilities

    monkeypatch.setattr(capabilities, "MODEL_DIR", tmp_path)
    (tmp_path / "avatar.vrm").write_bytes(b"glTF")

    body = client().get("/capabilities").json()

    assert body["avatar"]["model_present"] is True
    assert body["avatar"]["model_file"] == "avatar.vrm"


def test_the_report_counts_what_is_stored(tmp_path):
    from cryptography.fernet import Fernet

    api = client(
        memory_enabled=True,
        memory_encryption_key=Fernet.generate_key().decode(),
        memory_db_path=str(tmp_path / "m.db"),
        knowledge_path=str(tmp_path / "k.json"),
    )
    api.post("/knowledge", json={"title": "पुणे", "body": "पुणे महाराष्ट्रात आहे."})
    api.post("/events", json={"summary": "आज पाऊस पडला होता.", "user_consent": True})

    body = api.get("/capabilities").json()

    assert body["knowledge"]["entries"] == 1
    assert body["events"]["count"] == 1


def test_the_report_says_whether_the_eyes_can_describe(tmp_path):
    plain = client()
    assert plain.get("/capabilities").json()["vision"]["can_describe"] is False

    seeing = client(vision_enabled=True, vision_model="llava")
    vision = seeing.get("/capabilities").json()["vision"]

    assert vision["model"] == "llava"
    assert vision["can_describe"] is True


def test_a_vision_model_alone_is_not_enough(tmp_path):
    body = client(vision_model="llava").get("/capabilities").json()

    assert body["vision"]["model"] == "llava"
    assert body["vision"]["can_describe"] is False, "vision is still off"
