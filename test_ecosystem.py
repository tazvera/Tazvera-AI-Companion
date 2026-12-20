"""Chain and wallet knowledge may only come from a sourced fact."""

import pytest
from fastapi.testclient import TestClient

from config import Settings
from ecosystem import TOPICS, EcosystemFactError, coverage, validate
from main import create_app


def api(tmp_path) -> TestClient:
    # A fresh fact file per test: the store is real and would otherwise carry over.
    return TestClient(
        create_app(
            Settings(
                knowledge_path=str(tmp_path / "knowledge.json"),
                ecosystem_seed=False,  # these tests count their own facts
            )
        )
    )


def fact(**overrides) -> dict:
    base = {
        "topic": "fees",
        "title": "Transaction fee",
        "body": "A transfer costs the network fee shown in the wallet before you confirm.",
        "source": "Tazvera docs, fees page",
    }
    base.update(overrides)
    return base


# --- validation ------------------------------------------------------------


def test_a_sourced_fact_is_accepted():
    stored = validate(fact())

    assert stored.topic == "fees"
    assert stored.source


def test_an_unsourced_fact_is_refused():
    with pytest.raises(EcosystemFactError) as caught:
        validate(fact(source=""))

    assert "source" in str(caught.value)


def test_an_unknown_topic_is_refused():
    with pytest.raises(EcosystemFactError) as caught:
        validate(fact(topic="rumours"))

    assert "not one of the topics" in str(caught.value)


def test_every_topic_is_named_in_the_error_so_it_can_be_fixed():
    with pytest.raises(EcosystemFactError) as caught:
        validate(fact(topic="x"))

    for topic in TOPICS:
        assert topic in str(caught.value)


# --- coverage --------------------------------------------------------------


def test_an_empty_brain_says_every_topic_is_missing():
    report = coverage([])

    assert report["complete"] is False
    assert set(report["missing"]) == set(TOPICS)


def test_a_covered_topic_is_reported():
    class Row:
        topic = "fees"

    report = coverage([Row()])

    assert report["counts"]["fees"] == 1
    assert "fees" in report["documented"]
    assert "fees" not in report["missing"]


# --- through the API -------------------------------------------------------


def test_a_fact_is_stored_and_counted(tmp_path):
    client = api(tmp_path)
    saved = client.post("/ecosystem/facts", json=fact())

    assert saved.status_code == 200
    assert saved.json()["source"] == "Tazvera docs, fees page"

    report = client.get("/ecosystem/coverage").json()
    assert report["counts"]["fees"] == 1
    assert "security" in report["missing"]


def test_the_endpoint_refuses_a_fact_without_a_source(tmp_path):
    response = api(tmp_path).post("/ecosystem/facts", json=fact(source=""))

    assert response.status_code == 422
    # The body may be a validation list or a plain message; both must name the field.
    assert "source" in response.text


# --- is this question about a topic at all --------------------------------


def test_a_fee_question_is_recognised():
    from ecosystem import topic_of

    assert topic_of("transaction ची फी किती आहे?") == "fees"
    assert topic_of("What is the fee for a transfer?") == "fees"


def test_a_security_question_is_recognised():
    from ecosystem import topic_of

    assert topic_of("माझी seed phrase कोणाला सांगू?") == "security"


def test_ordinary_chat_is_not_a_chain_question():
    from ecosystem import topic_of

    assert topic_of("नमस्कार, कसे आहात?") is None
    assert topic_of("") is None


# --- importing a batch -----------------------------------------------------


def test_a_batch_is_stored_and_counted(tmp_path):
    client = api(tmp_path)
    response = client.post(
        "/ecosystem/import",
        json={
            "facts": [
                fact(topic="fees", title="Fee"),
                fact(topic="wallet", title="Balance"),
            ]
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["stored"] == 2
    assert body["refused"] == 0

    coverage_body = client.get("/ecosystem/coverage").json()
    assert coverage_body["counts"]["fees"] == 1
    assert coverage_body["counts"]["wallet"] == 1


def test_a_batch_with_a_bad_entry_stores_the_rest(tmp_path):
    """One unsourced fact must not throw away the good ones in the batch."""
    client = api(tmp_path)
    response = client.post(
        "/ecosystem/import",
        json={
            "facts": [
                fact(topic="fees", title="Fee"),
                {
                    "topic": "fees",
                    "title": "Unchecked claim",
                    "body": "A fee is always zero.",
                    "source": "  ",
                },
            ]
        },
    )

    body = response.json()

    assert response.status_code == 200
    assert body["stored"] == 1
    assert body["refused"] == 1
    assert body["problems"][0]["title"] == "Unchecked claim"


def test_an_empty_batch_is_refused(tmp_path):
    response = api(tmp_path).post("/ecosystem/import", json={"facts": []})

    assert response.status_code == 422


def test_the_chain_page_lists_every_topic(tmp_path):
    body = api(tmp_path).get("/chain").text

    for topic in TOPICS:
        assert topic in body
    assert "sourced fact" in body


def test_an_empty_topic_says_so(tmp_path):
    body = api(tmp_path).get("/chain").text

    assert "no sourced fact yet" in body
