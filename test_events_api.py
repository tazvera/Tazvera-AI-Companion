"""Past events, kept only with consent, and only when memory is on."""

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def memory_app(tmp_path, provider=None):
    return create_app(
        Settings(
            memory_enabled=True,
            memory_encryption_key=Fernet.generate_key().decode(),
            memory_db_path=str(tmp_path / "mem.db"),
        ),
        provider=provider,
    )


def test_a_new_install_keeps_no_events(tmp_path):
    api = TestClient(memory_app(tmp_path))

    assert api.get("/events").json()["count"] == 0


def test_an_event_needs_consent(tmp_path):
    api = TestClient(memory_app(tmp_path))

    response = api.post("/events", json={"summary": "आज पाऊस पडला होता."})

    assert response.status_code == 403


def test_an_event_is_saved_and_listed(tmp_path):
    api = TestClient(memory_app(tmp_path))

    saved = api.post(
        "/events",
        json={"summary": "आज पाऊस पडला होता.", "detail": "संध्याकाळी चार वाजता.", "user_consent": True},
    ).json()

    listing = api.get("/events").json()
    assert listing["count"] == 1
    assert listing["events"][0]["id"] == saved["id"]
    assert listing["events"][0]["summary"] == "आज पाऊस पडला होता."


def test_a_query_searches_instead_of_listing(tmp_path):
    api = TestClient(memory_app(tmp_path))
    api.post("/events", json={"summary": "पुण्याला गेलो होतो.", "user_consent": True})
    api.post("/events", json={"summary": "आज पाऊस पडला होता.", "user_consent": True})

    found = api.get("/events", params={"query": "पुण्याला"}).json()

    assert found["count"] == 1
    assert "पुण्या" in found["events"][0]["summary"]


def test_an_event_can_be_deleted(tmp_path):
    api = TestClient(memory_app(tmp_path))
    saved = api.post(
        "/events", json={"summary": "हटवायची नोंद आहे.", "user_consent": True}
    ).json()

    assert api.delete(f"/events/{saved['id']}").json()["deleted"] is True
    assert api.get("/events").json()["count"] == 0


def test_events_are_refused_when_memory_is_off():
    api = TestClient(create_app(Settings()))

    assert api.get("/events").status_code == 503
    assert api.post("/events", json={"summary": "काहीतरी", "user_consent": True}).status_code == 503


def test_a_relevant_past_event_reaches_the_provider(tmp_path):
    class Recorder:
        name = "recorder"

        def __init__(self):
            self.contexts = []

        def generate(self, message, language, context=""):
            self.contexts.append(context)
            return "मला आठवतंय ते पाऊस होतं भाई."

    provider = Recorder()
    api = TestClient(memory_app(tmp_path, provider))
    api.post(
        "/events",
        json={"summary": "आज पाऊस पडला होता.", "user_consent": True},
    )

    api.post("/chat", json={"message": "काल पाऊस पडला होता का?"})

    assert "पाऊस" in provider.contexts[0]


def test_an_unrelated_past_event_is_not_pushed_in(tmp_path):
    class Recorder:
        name = "recorder"

        def __init__(self):
            self.contexts = []

        def generate(self, message, language, context=""):
            self.contexts.append(context)
            return "मी तुझा सोबती आहे आणि मी ऐकतो आहे भाई."

    provider = Recorder()
    api = TestClient(memory_app(tmp_path, provider))
    api.post("/events", json={"summary": "आज पाऊस पडला होता.", "user_consent": True})

    api.post("/chat", json={"message": "दोन आणि तीन मिळून किती होतात?"})

    assert "पाऊस" not in provider.contexts[0]
