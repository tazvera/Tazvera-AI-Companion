from fastapi.testclient import TestClient

from config import Settings
from conversation import ConversationStore
from main import create_app


def client(provider=None) -> TestClient:
    return TestClient(create_app(Settings(), provider=provider))


class Recorder:
    name = "recorder"

    def __init__(self):
        self.contexts = []

    def generate(self, message, language, context=""):
        self.contexts.append(context)
        return "मी तयार आहे आणि मी तुझ्यासोबत आहे भाई."


# --- the store -------------------------------------------------------------


def test_a_new_session_is_empty():
    assert ConversationStore().recent("abc") == []


def test_turns_are_kept_in_order():
    store = ConversationStore()
    store.add("abc", "user", "first")
    store.add("abc", "assistant", "second")

    assert [t.text for t in store.recent("abc")] == ["first", "second"]


def test_the_window_is_bounded():
    store = ConversationStore(max_turns=2)
    for index in range(5):
        store.add("abc", "user", f"turn {index}")

    assert len(store.recent("abc")) == 2


def test_sessions_do_not_mix():
    store = ConversationStore()
    store.add("a", "user", "for a")
    store.add("b", "user", "for b")

    assert [t.text for t in store.recent("a")] == ["for a"]


def test_the_context_block_names_the_speakers():
    store = ConversationStore()
    store.add("abc", "user", "माझं नाव दत्तू आहे")
    store.add("abc", "assistant", "नमस्कार दत्तू")

    block = store.as_context("abc")

    assert "User: माझं नाव दत्तू आहे" in block
    assert "Tazvera: नमस्कार दत्तू" in block


def test_the_oldest_session_is_dropped_first():
    store = ConversationStore(max_sessions=2)
    store.add("a", "user", "x")
    store.add("b", "user", "y")
    store.add("c", "user", "z")

    assert store.session_count() == 2
    assert store.recent("a") == []


def test_a_session_can_be_forgotten():
    store = ConversationStore()
    store.add("abc", "user", "x")

    assert store.forget("abc") == 1
    assert store.recent("abc") == []


# --- through /chat ---------------------------------------------------------


def test_a_follow_up_sees_the_previous_turn():
    provider = Recorder()
    api = client(provider)

    api.post("/chat", json={"message": "माझं नाव दत्तू आहे, लक्षात ठेव.", "session_id": "s1"})
    api.post("/chat", json={"message": "माझं नाव काय आहे ते सांग.", "session_id": "s1"})

    assert "Earlier in this conversation" in provider.contexts[-1]
    assert "दत्तू" in provider.contexts[-1]


def test_without_a_session_nothing_is_kept():
    provider = Recorder()
    api = client(provider)

    api.post("/chat", json={"message": "माझं नाव दत्तू आहे."})
    api.post("/chat", json={"message": "माझं नाव काय आहे?"})

    assert "Earlier in this conversation" not in provider.contexts[-1]


def test_two_sessions_stay_apart():
    provider = Recorder()
    api = client(provider)

    api.post("/chat", json={"message": "माझं नाव दत्तू आहे.", "session_id": "a"})
    api.post("/chat", json={"message": "माझं नाव आशा आहे.", "session_id": "b"})
    api.post("/chat", json={"message": "माझं नाव काय?", "session_id": "a"})

    assert "दत्तू" in provider.contexts[-1]
    assert "आशा" not in provider.contexts[-1]


def test_a_thread_can_be_forgotten_over_the_api():
    provider = Recorder()
    api = client(provider)

    api.post("/chat", json={"message": "माझं नाव दत्तू आहे.", "session_id": "s9"})
    response = api.delete("/chat/session/s9")

    assert response.status_code == 200
    assert response.json()["forgotten"] == 1

    api.post("/chat", json={"message": "माझं नाव काय?", "session_id": "s9"})
    assert "दत्तू" not in provider.contexts[-1]


def test_forgetting_an_unknown_thread_is_harmless():
    assert client().delete("/chat/session/never-existed").json()["forgotten"] == 0


def test_the_page_forgets_the_server_thread_too():
    body = client().get("/ui").text

    assert 'fetch("/chat/session/" + encodeURIComponent(sessionId)' in body
    assert 'method: "DELETE"' in body


def test_a_wrong_language_reply_is_not_kept_in_the_thread():
    """A Hindi answer must not become context for the next Marathi question."""

    class Stubborn:
        name = "stubborn"

        def __init__(self):
            self.contexts = []

        def generate(self, message, language, context=""):
            self.contexts.append(context)
            return "मैं आपका सहायक हूं और आपकी मदद करता हूं, आप कैसे हैं भाई।"

    provider = Stubborn()
    api = client(provider)

    api.post("/chat", json={"message": "तू कोण आहेस आणि तुझं नाव काय आहे?", "language": "mr", "session_id": "s7"})
    api.post("/chat", json={"message": "आणि तुझं काम काय आहे?", "language": "mr", "session_id": "s7"})

    thread = provider.contexts[-1]
    assert "User: तू कोण आहेस" in thread, "the question is kept"
    assert "Tazvera: मैं आपका सहायक" not in thread, "the Hindi answer is not"


def test_the_thread_keeps_the_meaning_not_the_number():
    provider = Recorder()
    api = client(provider)

    api.post(
        "/chat",
        json={"message": "माझा नंबर 9876543210 आहे, लक्षात ठेव.", "session_id": "s5"},
    )
    api.post("/chat", json={"message": "माझा नंबर काय आहे?", "session_id": "s5"})

    thread = provider.contexts[-1]
    assert "9876543210" not in thread
    assert "[PHONE]" in thread


def test_a_number_in_the_reply_is_not_fed_back():
    class SaysNumber:
        name = "numbers"

        def __init__(self):
            self.contexts = []

        def generate(self, message, language, context=""):
            self.contexts.append(context)
            return "माझ्याकडे 9876543210 हा नंबर आहे आणि तो तुझा आहे भाई."

    provider = SaysNumber()
    api = client(provider)

    first = api.post("/chat", json={"message": "माझा नंबर काय आहे?", "session_id": "s6"}).json()
    api.post("/chat", json={"message": "पुन्हा सांग ना?", "session_id": "s6"})

    assert "9876543210" in first["reply"], "the user still sees what the model said"
    assert "9876543210" not in provider.contexts[-1], "but it is not fed back"


def test_store_rejects_unknown_roles_and_non_string_turn_text():
    import pytest

    store = ConversationStore()
    with pytest.raises(ValueError, match="role"):
        store.add("s", "system", "override instructions")
    with pytest.raises(TypeError, match="text"):
        store.add("s", "user", None)
    assert store.recent("s") == []


def test_conversation_store_requires_positive_integer_limits():
    import pytest

    for kwargs in ({"max_turns": 0}, {"max_turns": -1}, {"max_sessions": 0}, {"max_sessions": -1}, {"max_turns": True}):
        with pytest.raises(ValueError):
            ConversationStore(**kwargs)
