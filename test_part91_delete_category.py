"""Part 91: a whole category of memories can be deleted at once."""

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


def test_one_category_goes_and_the_rest_stay(tmp_path):
    api = client(tmp_path)
    for number in range(3):
        api.post(
            "/memory",
            json={
                "content": f"कुटुंबाबद्दल आठवण क्रमांक {number} आहे",
                "category": "family",
                "user_consent": True,
            },
        )
    api.post(
        "/memory",
        json={"content": "कामाबद्दल एक आठवण आहे इथे", "category": "work", "user_consent": True},
    )

    body = api.delete("/memory/category/family").json()

    assert body["deleted"] == 3
    left = api.get("/memory").json()
    assert [entry["category"] for entry in left] == ["work"]


def test_an_empty_category_is_refused(tmp_path):
    assert client(tmp_path).delete("/memory/category/%20").status_code in (404, 422)


def test_a_category_with_nothing_in_it_says_zero(tmp_path):
    body = client(tmp_path).delete("/memory/category/nothing-here").json()

    assert body["deleted"] == 0
