"""Part 92: the drawer lists the memory categories, each with a delete button."""

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def client(tmp_path):
    return TestClient(
        create_app(
            Settings(
                knowledge_path=str(tmp_path / "k.json"),
                ecosystem_seed=False,
                memory_enabled=True,
                memory_encryption_key=Fernet.generate_key().decode(),
                memory_db_path=str(tmp_path / "memory.db"),
            )
        )
    )


def test_the_section_is_in_the_drawer(tmp_path):
    page = client(tmp_path).get("/ui").text

    assert 'id="memCategories"' in page
    assert "function loadCategories" in page


def test_each_category_gets_one_button(tmp_path):
    page = client(tmp_path).get("/ui").text

    assert '"Forget all "' in page
    assert "/memory/category/" in page


def test_the_delete_route_still_works(tmp_path):
    api = client(tmp_path)
    api.post(
        "/memory",
        json={"content": "कुटुंबाबद्दल आठवण आहे इथे", "category": "family", "user_consent": True},
    )

    body = api.delete("/memory/category/family").json()

    assert body["deleted"] == 1
    assert api.get("/memory").json() == []
