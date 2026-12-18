from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from brain import (
    MEMORY_CONTEXT_LIMIT,
    NullProvider,
    build_memory_context,
    build_prompt,
    detect_sensitive_intent,
)
from config import Settings
from main import create_app
from memory import MemoryEntry


class RecordingProvider:
    name = "recording"

    def __init__(self) -> None:
        self.contexts: list[str] = []

    def generate(self, message: str, language: str, context: str = "") -> str | None:
        self.contexts.append(context)
        return "reply"


def entry(content: str, category: str = "general") -> MemoryEntry:
    return MemoryEntry(
        id=content,
        category=category,
        content=content,
        language="mr",
        created_at="2026-12-15T00:00:00+00:00",
    )


# --- sensitive intent ------------------------------------------------------


def test_english_money_request_is_sensitive():
    assert detect_sensitive_intent("please transfer 500 to my friend") is True


def test_english_wallet_request_is_sensitive():
    assert detect_sensitive_intent("sync wallet now") is True


def test_marathi_send_request_is_sensitive():
    assert detect_sensitive_intent("मला पैसे पाठव") is True


def test_hindi_send_request_is_sensitive():
    assert detect_sensitive_intent("मुझे पैसे भेजो") is True


def test_ordinary_message_is_not_sensitive():
    assert detect_sensitive_intent("नमस्कार, कसे आहात?") is False


def test_empty_message_is_not_sensitive():
    assert detect_sensitive_intent("") is False


# --- memory context and prompt --------------------------------------------


def test_no_memories_produce_no_context():
    assert build_memory_context([]) == ""


def test_memory_context_is_formatted_with_categories():
    context = build_memory_context([entry("माझे नाव दत्तू", "personal")])

    assert "माझे नाव दत्तू" in context
    assert "[personal]" in context


def test_memory_context_is_capped():
    entries = [entry(f"memory {index}") for index in range(10)]

    context = build_memory_context(entries)

    assert context.count("- [") == MEMORY_CONTEXT_LIMIT


def test_prompt_carries_language_instruction_and_message():
    prompt = build_prompt("नमस्कार", "mr", "User-approved memories:\n- [x] y\n")

    assert "Marathi" in prompt
    assert "नमस्कार" in prompt
    assert "y" in prompt


def test_prompt_without_context_still_works():
    prompt = build_prompt("hello", "en")

    assert "English" in prompt
    assert "hello" in prompt
    assert "memories" not in prompt


# --- chat behaviour --------------------------------------------------------


def test_sensitive_message_creates_a_pending_action():
    app = create_app(Settings())
    client = TestClient(app)

    body = client.post("/chat", json={"message": "please transfer 500"}).json()

    assert body["requires_approval"] is True
    assert body["status"] == "approval_required"
    assert body["pending_action"]["status"] == "pending"

    pending = client.get("/actions/pending").json()
    assert [item["action_id"] for item in pending] == [body["pending_action"]["action_id"]]


def test_sensitive_notice_is_in_the_reply_language():
    client = TestClient(create_app(Settings()))

    body = client.post(
        "/chat", json={"message": "मला पैसे पाठव", "language": "mr"}
    ).json()

    assert "मंजुरी" in body["reply"]


def test_ordinary_message_creates_no_action():
    client = TestClient(create_app(Settings()))

    body = client.post("/chat", json={"message": "नमस्कार"}).json()

    assert body["requires_approval"] is False
    assert body["pending_action"] is None
    assert client.get("/actions/pending").json() == []


def test_approved_sensitive_action_runs_its_handler():
    app = create_app(Settings())
    app.state.permissions.register_handler(
        "tazvera_ecosystem_sync", lambda payload: {"synced": True}
    )
    client = TestClient(app)

    action_id = client.post(
        "/chat", json={"message": "sync wallet", "language": "en"}
    ).json()["pending_action"]["action_id"]

    approved = client.post(f"/actions/{action_id}/approve")

    assert approved.json()["status"] == "executed"
    assert approved.json()["result"] == {"synced": True}


# --- memory in chat --------------------------------------------------------


def memory_app(tmp_path, provider=None):
    settings = Settings(
        memory_enabled=True,
        memory_encryption_key=Fernet.generate_key().decode(),
        memory_db_path=str(tmp_path / "chat.db"),
    )
    return create_app(settings, provider=provider)


def test_memories_are_passed_to_the_provider(tmp_path):
    provider = RecordingProvider()
    client = TestClient(memory_app(tmp_path, provider))
    client.post(
        "/memory",
        json={"content": "मला मराठी आवडते", "category": "preference", "user_consent": True},
    )

    # The question shares words with the memory, which is what makes it
    # relevant now that only matching memories are sent.
    body = client.post("/chat", json={"message": "मला मराठी का आवडते ते सांग"}).json()

    assert body["memory_used_count"] == 1
    assert "मला मराठी आवडते" in provider.contexts[0]


def test_an_unrelated_memory_is_not_passed(tmp_path):
    provider = RecordingProvider()
    client = TestClient(memory_app(tmp_path, provider))
    client.post(
        "/memory",
        json={"content": "मला मराठी आवडते", "category": "preference", "user_consent": True},
    )

    body = client.post("/chat", json={"message": "आज हवामान कसं आहे?"}).json()

    assert body["memory_used_count"] == 0
    assert "मला मराठी आवडते" not in provider.contexts[0]


def test_no_provider_means_no_memory_context(tmp_path):
    client = TestClient(memory_app(tmp_path))
    client.post("/memory", json={"content": "secret", "user_consent": True})

    body = client.post("/chat", json={"message": "नमस्कार"}).json()

    assert body["memory_used_count"] == 0


def test_wrong_memory_key_does_not_break_chat(tmp_path):
    provider = RecordingProvider()
    settings = Settings(
        memory_enabled=True,
        memory_encryption_key=Fernet.generate_key().decode(),
        memory_db_path=str(tmp_path / "chat.db"),
    )
    app = create_app(settings, provider=provider)
    TestClient(app).post("/memory", json={"content": "x", "user_consent": True})

    # A different key on the same database: decryption must fail safely.
    other = create_app(
        Settings(
            memory_enabled=True,
            memory_encryption_key=Fernet.generate_key().decode(),
            memory_db_path=str(tmp_path / "chat.db"),
        ),
        provider=RecordingProvider(),
    )

    response = TestClient(other).post("/chat", json={"message": "नमस्कार"})

    assert response.status_code == 200
    assert response.json()["memory_used_count"] == 0
    assert response.json()["reply"] == "reply"


def test_null_provider_accepts_context():
    assert NullProvider().generate("hi", "en", "context") is None
