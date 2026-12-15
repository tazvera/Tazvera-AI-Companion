import json

import pytest

import dataset
from dataset import (
    DatasetValidationError,
    TrainingSample,
    export_clean_jsonl,
    get_seed_samples,
)


def sample(**overrides) -> TrainingSample:
    options = {
        "language": "en",
        "category": "identity",
        "instruction": "Who are you?",
        "output": "I am Tazvera AI Companion.",
    }
    options.update(overrides)
    return TrainingSample(**options)


# --- validation ------------------------------------------------------------


def test_a_valid_sample_serialises_without_escaping_devanagari():
    line = sample(
        language="mr", instruction="तू कोण आहेस?", output="मी Tazvera आहे."
    ).to_jsonl_line()

    assert "तू कोण आहेस?" in line
    assert json.loads(line)["language"] == "mr"


@pytest.mark.parametrize("language", ["fr", "english", "", "EN"])
def test_unsupported_languages_are_refused(language):
    with pytest.raises(DatasetValidationError, match="language"):
        sample(language=language).validate()


@pytest.mark.parametrize("field", ["instruction", "output"])
def test_empty_fields_are_refused(field):
    with pytest.raises(DatasetValidationError, match="non-empty"):
        sample(**{field: "   "}).validate()


@pytest.mark.parametrize(
    "text",
    [
        "my key is AIzaSyABCDEFGHIJKLMNOP",
        "token sk-abcdefghijklmnopqrstuvwx",
        "ghp_abcdefghijklmnopqrstuvwx",
        "-----BEGIN RSA PRIVATE KEY-----",
    ],
)
def test_secret_looking_content_is_refused(text):
    with pytest.raises(DatasetValidationError, match="secret"):
        sample(output=text).validate()


def test_a_sample_with_a_secret_is_never_written(tmp_path):
    target = tmp_path / "out.jsonl"

    with pytest.raises(DatasetValidationError):
        export_clean_jsonl([sample(output="AIzaSyABCDEFGHIJKLMNOP")], str(target))


# --- export ----------------------------------------------------------------


def test_export_writes_valid_jsonl(tmp_path):
    target = tmp_path / "out.jsonl"

    written = export_clean_jsonl([sample(), sample(language="hi", instruction="आप कौन हैं?")], str(target))

    assert written == 2
    lines = target.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2
    assert all(json.loads(line)["instruction"] for line in lines)


def test_duplicate_samples_are_dropped(tmp_path):
    target = tmp_path / "out.jsonl"

    written = export_clean_jsonl([sample(), sample(), sample()], str(target))

    assert written == 1
    assert len(target.read_text(encoding="utf-8").splitlines()) == 1


def test_same_instruction_in_another_language_is_kept(tmp_path):
    target = tmp_path / "out.jsonl"

    written = export_clean_jsonl([sample(), sample(language="mr")], str(target))

    assert written == 2


# --- seeds -----------------------------------------------------------------


def test_seed_set_covers_three_languages_and_refusals():
    seeds = get_seed_samples()

    assert {item.language for item in seeds} == {"en", "hi", "mr"}
    assert {item.category for item in seeds} == {"identity", "security_refusal"}

    for language in ("en", "hi", "mr"):
        categories = {item.category for item in seeds if item.language == language}
        assert categories == {"identity", "security_refusal"}


def test_every_seed_sample_is_valid():
    for item in get_seed_samples():
        item.validate()


def test_cli_writes_the_seed_file(tmp_path, capsys):
    target = tmp_path / "seed.jsonl"

    exit_code = dataset.main(["dataset.py", str(target)])

    assert exit_code == 0
    assert "wrote 6 samples" in capsys.readouterr().out
    assert len(target.read_text(encoding="utf-8").splitlines()) == 6
