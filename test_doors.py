"""Three doors, one brain: the personal page, the wallet and the chain."""

from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def client(tmp_path) -> TestClient:
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    )


def test_every_door_answers(tmp_path):
    api = client(tmp_path)

    for door in ("/ui", "/wallet", "/chain"):
        assert api.get(door).status_code == 200, door


def test_the_doors_do_not_pretend_to_send_money(tmp_path):
    api = client(tmp_path)

    for door in ("/wallet", "/chain"):
        body = api.get(door).text.lower()
        assert "send money" not in body
        assert "transfer" not in body


def test_the_face_is_shared_not_copied(tmp_path):
    """Each door may embed /face; none may redraw it."""
    api = client(tmp_path)

    assert "/face" in api.get("/ui").text
    assert "getContext(" not in api.get("/wallet").text
    assert "getContext(" not in api.get("/chain").text


def test_the_companion_links_to_the_other_doors(tmp_path):
    body = client(tmp_path).get("/ui").text

    for door in ("/face", "/wallet", "/chain"):
        assert f'href="{door}"' in body, door


def test_the_doors_can_send_the_client_key(tmp_path):
    api = client(tmp_path)

    for door in ("/wallet", "/chain"):
        body = api.get(door).text
        assert "X-Tazvera-Key" in body, door
        assert 'localStorage.getItem("tazvera_key")' in body, door

    assert 'localStorage.setItem(KEY_STORE' in api.get("/ui").text


def test_a_door_without_the_key_says_where_to_put_it(tmp_path):
    body = client(tmp_path).get("/wallet").text

    assert "Key needed" in body
    assert 'href="/ui"' in body
