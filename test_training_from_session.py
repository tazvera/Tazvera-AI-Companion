"""Session → training records: scrubbed pairs, no model, no disk write."""

from fastapi.testclient import TestClient

from config import Settings
from conversation import ConversationStore
from main import create_app
from training.export import export_thread_records, turns_from_thread


def test_turns_from_thread_pairs_user_and_assistant():
    thread = [
        type("T", (), {"role": "user", "text": "नमस्कार?"})(),
        type("T", (), {"role": "assistant", "text": "नमस्कार, मी Tazvera आहे."})(),
        type("T", (), {"role": "user", "text": "alone"})(),
    ]
    pairs = turns_from_thread(thread, language="mr")
    assert len(pairs) == 1
    assert pairs[0].instruction == "नमस्कार?"
    assert "Tazvera" in pairs[0].response


def test_export_scrubs_secrets_from_records():
    thread = [
        type("T", (), {"role": "user", "text": "my key is sk-abcdefghijklmnopqrstuvwx"})(),
        type("T", (), {"role": "assistant", "text": "I will not store that."})(),
    ]
    records = export_thread_records(thread, language="en")
    assert len(records) == 1
    assert "sk-abcdefghijklmnopqrstuvwx" not in records[0].instruction


def test_training_from_session_endpoint():
    app = create_app(Settings(knowledge_path="knowledge.json"))
    store = app.state.conversations
    store.add("s1", "user", "पुणे कुठे आहे?")
    store.add("s1", "assistant", "पुणे महाराष्ट्रात आहे.")
    client = TestClient(app)

    response = client.get("/training/from-session", params={"session_id": "s1", "language": "mr"})
    assert response.status_code == 200
    body = response.json()
    assert body["mode"] == "records_only"
    assert body["count"] == 1
    assert body["records"][0]["instruction"] == "पुणे कुठे आहे?"
    assert "महाराष्ट्र" in body["records"][0]["response"]
    assert "does not train" in body["note"].lower()


def test_training_from_session_rejects_bad_language():
    client = TestClient(create_app(Settings(knowledge_path="knowledge.json")))
    response = client.get(
        "/training/from-session", params={"session_id": "x", "language": "fr"}
    )
    assert response.status_code == 422


def test_empty_session_returns_zero_records():
    client = TestClient(create_app(Settings(knowledge_path="knowledge.json")))
    response = client.get("/training/from-session", params={"session_id": "nobody"})
    assert response.status_code == 200
    assert response.json()["count"] == 0
