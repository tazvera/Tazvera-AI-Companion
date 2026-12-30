"""Part 5: names, numbers and sources are copied, never invented."""

from fastapi.testclient import TestClient

from config import Settings
from main import create_app
from preserve import instruction, invented_numbers, numbers_in


def test_numbers_are_read_with_their_commas():
    assert numbers_in("फी 1,000 SHM आहे") == {"1000"}
    assert numbers_in("no numbers here") == set()


def test_a_number_that_was_given_is_allowed():
    assert invented_numbers("फी 12 आहे", "फी 12 आहे") == []


def test_a_number_that_was_never_given_is_caught():
    assert invented_numbers("फी 47 आहे", "फी 12 आहे") == ["47"]


def test_the_prompt_says_to_copy_exactly():
    assert "exactly as given" in instruction()


def test_the_chat_flags_an_invented_number(tmp_path):
    class Inventor:
        name = "inventor"

        def generate(self, message, language, context=""):
            return "फी 47 SHM आहे."

    client = TestClient(
        create_app(
            Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False),
            provider=Inventor(),
        )
    )

    body = client.post("/chat", json={"message": "फी किती आहे?", "language": "mr"}).json()

    assert any("47" in issue for issue in body["self_check_issues"])


def test_signed_numbers_keep_their_sign_in_the_preservation_check():
    assert numbers_in("balance -12.5") == {"-12.5"}
    assert invented_numbers("balance -12.5", "balance 12.5") == ["-12.5"]
    assert invented_numbers("balance +12.5", "balance -12.5") == ["12.5"]
