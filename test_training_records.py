import json

import pytest

from training.records import (
    ALLOWED_CATEGORIES,
    DatasetPipeline,
    DatasetQualityError,
    TrainingRecord,
    build_seed_records,
)


def record(**overrides) -> TrainingRecord:
    options = {
        "record_id": "taz-en-100",
        "language": "en",
        "category": "identity",
        "instruction": "Who are you and where does my data go?",
        "response": "I am Tazvera AI Companion and I run locally on your machine.",
    }
    options.update(overrides)
    return TrainingRecord(**options)


# --- record validation -----------------------------------------------------


def test_a_valid_record_serialises():
    data = record().to_dict()

    assert data["language"] == "en"
    assert data["category"] == "identity"
    assert data["source"] == "tazvera_curated"


@pytest.mark.parametrize("language", ["fr", "", "EN"])
def test_unsupported_language_is_refused(language):
    with pytest.raises(DatasetQualityError, match="language"):
        record(language=language).validate()


@pytest.mark.parametrize("category", ["random", "", "Security_Refusal"])
def test_unsupported_category_is_refused(category):
    with pytest.raises(DatasetQualityError, match="category"):
        record(category=category).validate()


def test_a_short_instruction_is_refused():
    with pytest.raises(DatasetQualityError, match="too short"):
        record(instruction="hi").validate()


def test_a_short_response_is_refused():
    with pytest.raises(DatasetQualityError, match="too short"):
        record(response="ok").validate()


def test_a_hindi_response_must_be_in_devanagari():
    with pytest.raises(DatasetQualityError, match="Devanagari"):
        record(
            language="hi",
            response="This is plain English text for a Hindi row.",
        ).validate()


def test_a_marathi_response_must_be_in_devanagari():
    with pytest.raises(DatasetQualityError, match="Devanagari"):
        record(
            language="mr",
            response="This is plain English text for a Marathi row.",
        ).validate()


@pytest.mark.parametrize(
    "text,rule",
    [
        ("key AIzaSyABCDEFGHIJKLMNOP", "google_api_key"),
        ("token sk-abcdefghijklmnopqrstuvwx", "openai_api_key"),
        ("token ghp_abcdefghijklmnopqrstuvwx", "github_token"),
        ("0x" + "a" * 64, "hex_private_key"),
        ("-----BEGIN RSA PRIVATE KEY-----", "pem_private_key"),
        ("password=hunter2hunter2", "password_assignment"),
        ("mail me at someone@example.com", "email_pii"),
        ("call 9876543210 now", "phone_pii"),
    ],
)
def test_privacy_patterns_are_refused(text, rule):
    with pytest.raises(DatasetQualityError, match=rule):
        record(response=f"Here is the detail: {text} please keep it.").validate()


def test_the_matched_secret_is_never_repeated_in_the_error():
    with pytest.raises(DatasetQualityError) as caught:
        record(response="my key is AIzaSyABCDEFGHIJKLMNOP ok").validate()

    assert "AIzaSyABCDEFGHIJKLMNOP" not in str(caught.value)


def test_metadata_is_scanned_too():
    with pytest.raises(DatasetQualityError, match="email_pii"):
        record(metadata={"contact": "someone@example.com"}).validate()


# --- fingerprints and dedup ------------------------------------------------


def test_the_fingerprint_is_stable_across_whitespace():
    first = record(instruction="Who  are you?", response="I am  Tazvera.")
    second = record(instruction="who are you?", response="i am tazvera.")

    assert first.normalized_fingerprint() == second.normalized_fingerprint()


def test_a_duplicate_is_skipped_and_counted():
    pipeline = DatasetPipeline()
    pipeline.add_record(record())
    added = pipeline.add_record(record(record_id="taz-en-101"))

    assert added is False
    assert pipeline.duplicate_count == 1
    assert pipeline.stats()["total_valid"] == 1


def test_the_same_instruction_in_another_language_is_kept():
    pipeline = DatasetPipeline()
    pipeline.add_record(record())
    pipeline.add_record(
        record(
            record_id="taz-hi-100",
            language="hi",
            response="मैं Tazvera AI Companion हूँ और स्थानीय रूप से चलता हूँ।",
        )
    )

    assert pipeline.stats()["total_valid"] == 2


def test_strict_mode_raises_and_lenient_mode_counts():
    pipeline = DatasetPipeline()

    with pytest.raises(DatasetQualityError):
        pipeline.add_record(record(language="fr"), strict=True)

    assert pipeline.add_record(record(language="fr"), strict=False) is False
    assert pipeline.stats()["rejected_invalid"] == 2


# --- stats and split -------------------------------------------------------


def test_stats_count_languages_and_categories():
    pipeline = DatasetPipeline()
    pipeline.add_many(build_seed_records())

    stats = pipeline.stats()

    assert stats["total_valid"] == 9
    assert stats["by_language"] == {"en": 3, "hi": 3, "mr": 3}
    assert stats["by_category"]["security_refusal"] == 3


def test_split_is_stratified_and_deterministic():
    pipeline = DatasetPipeline()
    pipeline.add_many(build_seed_records())

    train, evaluation = pipeline.split_train_eval(eval_ratio=0.34)
    again_train, again_eval = pipeline.split_train_eval(eval_ratio=0.34)

    assert [r.record_id for r in evaluation] == [r.record_id for r in again_eval]
    assert [r.record_id for r in train] == [r.record_id for r in again_train]
    assert {r.language for r in evaluation} == {"en", "hi", "mr"}
    assert len(train) + len(evaluation) == 9


@pytest.mark.parametrize("ratio", [0, 0.5, -0.1, 1.0])
def test_an_invalid_eval_ratio_is_refused(ratio):
    pipeline = DatasetPipeline()
    pipeline.add_many(build_seed_records())

    with pytest.raises(ValueError):
        pipeline.split_train_eval(eval_ratio=ratio)


def test_export_writes_one_json_object_per_line(tmp_path):
    pipeline = DatasetPipeline()
    pipeline.add_many(build_seed_records())
    target = tmp_path / "train.jsonl"

    written = pipeline.export_jsonl(pipeline.records, str(target))

    lines = target.read_text(encoding="utf-8").splitlines()
    assert written == 9 == len(lines)
    assert json.loads(lines[0])["record_id"]


# --- seed set --------------------------------------------------------------


def test_every_seed_record_is_valid():
    for item in build_seed_records():
        item.validate()


def test_the_seed_set_covers_every_category_that_matters():
    categories = {item.category for item in build_seed_records()}

    assert {"identity", "security_refusal", "chain_read_only"} <= categories
    assert categories <= ALLOWED_CATEGORIES


def test_every_language_has_a_refusal_example():
    seeds = build_seed_records()

    for language in ("en", "hi", "mr"):
        assert any(
            item.language == language and item.category == "security_refusal"
            for item in seeds
        )


@pytest.mark.parametrize(
    "field,value",
    [
        ("record_id", "AIzaSyABCDEFGHIJKLMNOP"),
        ("source", "sk-abcdefghijklmnopqrstuvwx"),
    ],
)
def test_a_secret_in_the_identifier_or_source_is_refused(field, value):
    with pytest.raises(DatasetQualityError, match="Privacy violation"):
        record(**{field: value}).validate()
