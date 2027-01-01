import json
from pathlib import Path

import pytest

import training.pipeline as pipeline_module
from training.pipeline import (
    MANIFEST_NAME,
    TrainingConfig,
    TrainingConfigError,
    main,
    prepare_workspace,
    sha256_file,
)
from training.records import TrainingRecord, build_seed_records


# --- configuration ---------------------------------------------------------


def test_the_default_configuration_is_safe():
    TrainingConfig().validate()


@pytest.mark.parametrize("name", ["gpt-small", "llama", ""])
def test_the_model_name_must_use_the_tazvera_namespace(name):
    with pytest.raises(TrainingConfigError, match="namespace"):
        TrainingConfig(model_family_name=name).validate()


def test_offline_only_cannot_be_turned_off():
    with pytest.raises(TrainingConfigError, match="offline_only"):
        TrainingConfig(offline_only=False).validate()


@pytest.mark.parametrize(
    "overrides",
    [
        {"lora_rank": 0},
        {"lora_alpha": 0},
        {"max_seq_length": 128},
        {"learning_rate": 0},
        {"learning_rate": 0.5},
        {"num_epochs": 0},
        {"batch_size": 0},
    ],
)
def test_an_invalid_hyperparameter_is_refused(overrides):
    with pytest.raises(TrainingConfigError):
        TrainingConfig(**overrides).validate()


# --- workspace -------------------------------------------------------------


def test_workspace_writes_splits_and_a_manifest(tmp_path):
    workspace = prepare_workspace(TrainingConfig(), tmp_path)

    assert (tmp_path / "train.jsonl").exists()
    assert (tmp_path / "eval.jsonl").exists()
    assert (tmp_path / MANIFEST_NAME).exists()

    manifest = json.loads((tmp_path / MANIFEST_NAME).read_text(encoding="utf-8"))
    assert manifest["sovereign_model"] == "tazvera-slm:0.1.0-foundation"
    assert manifest["training_config"]["offline_only"] is True
    assert manifest["dataset_stats"]["total_valid"] == 9
    assert "No training was run" in manifest["note"]
    assert workspace.stats["total_valid"] == 9


def test_the_manifest_hashes_match_the_written_files(tmp_path):
    prepare_workspace(TrainingConfig(), tmp_path)

    manifest = json.loads((tmp_path / MANIFEST_NAME).read_text(encoding="utf-8"))

    assert manifest["files"]["train.jsonl"] == sha256_file(tmp_path / "train.jsonl")
    assert manifest["files"]["eval.jsonl"] == sha256_file(tmp_path / "eval.jsonl")


def test_the_split_is_reproducible(tmp_path):
    first = prepare_workspace(TrainingConfig(), tmp_path / "a")
    second = prepare_workspace(TrainingConfig(), tmp_path / "b")

    assert first.files == second.files


def test_the_entire_manifest_is_reproducible(tmp_path):
    first_dir = tmp_path / "first"
    second_dir = tmp_path / "second"

    prepare_workspace(TrainingConfig(), first_dir)
    prepare_workspace(TrainingConfig(), second_dir)

    first = json.loads((first_dir / MANIFEST_NAME).read_text(encoding="utf-8"))
    second = json.loads((second_dir / MANIFEST_NAME).read_text(encoding="utf-8"))

    assert first == second


def test_every_record_lands_in_exactly_one_split(tmp_path):
    prepare_workspace(TrainingConfig(), tmp_path)

    train = [
        json.loads(line)
        for line in (tmp_path / "train.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    evaluation = [
        json.loads(line)
        for line in (tmp_path / "eval.jsonl").read_text(encoding="utf-8").splitlines()
    ]

    train_ids = {row["record_id"] for row in train}
    eval_ids = {row["record_id"] for row in evaluation}

    assert not train_ids & eval_ids
    assert len(train_ids | eval_ids) == 9


def test_no_training_records_is_an_error(tmp_path):
    with pytest.raises(TrainingConfigError, match="No training records"):
        prepare_workspace(TrainingConfig(), tmp_path, records=[])


def test_a_privacy_violation_stops_the_workspace(tmp_path):
    bad = TrainingRecord(
        record_id="taz-en-999",
        language="en",
        category="identity",
        instruction="Who are you and where does my data go?",
        response="Write to someone@example.com for the key AIzaSyABCDEFGHIJKLMNOP.",
    )

    with pytest.raises(Exception):
        prepare_workspace(TrainingConfig(), tmp_path, records=[bad])


def test_a_custom_record_set_is_used_when_given(tmp_path):
    record = TrainingRecord(
        record_id="taz-en-001",
        language="en",
        category="identity",
        instruction="Who are you and where does my data go?",
        response="I am Tazvera AI Companion, running locally on your machine.",
    )

    workspace = prepare_workspace(TrainingConfig(), tmp_path, records=[record])

    assert workspace.stats["total_valid"] == 1


# --- CLI -------------------------------------------------------------------


def test_the_cli_prepares_a_workspace(tmp_path, capsys, monkeypatch):
    monkeypatch.chdir(tmp_path)

    exit_code = main([str(tmp_path / "sovereign_v1")])

    output = capsys.readouterr().out
    assert exit_code == 0
    assert "Prepared" in output
    assert "9 valid" in output
    assert (tmp_path / "sovereign_v1" / MANIFEST_NAME).exists()


def test_no_training_module_imports_a_network_client():
    """The training path must stay offline: no HTTP client anywhere in it."""
    package = Path(pipeline_module.__file__).parent

    for module in sorted(package.glob("*.py")):
        source = module.read_text(encoding="utf-8")
        for forbidden in ("import requests", "import urllib", "import http.client", "import socket"):
            assert forbidden not in source, f"{module.name} imports {forbidden}"
