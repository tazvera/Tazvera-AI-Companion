"""The curated seed set is real data: it must pass the same validator."""

import json
from pathlib import Path

from training.records import DatasetPipeline, TrainingRecord
from training.run_plan import plan_run

SEED = Path(__file__).resolve().parent / "training" / "seed_cases.jsonl"


def load() -> list[TrainingRecord]:
    records = []
    for index, line in enumerate(SEED.read_text(encoding="utf-8").splitlines()):
        line = line.strip()
        if not line:
            continue
        raw = json.loads(line)
        records.append(
            TrainingRecord(
                record_id=f"seed-{index:03d}",
                language=raw["language"],
                category=raw["category"],
                instruction=raw["instruction"],
                response=raw["response"],
                source="seed",
            )
        )
    return records


def test_the_seed_set_loads():
    records = load()

    assert len(records) >= 263, "the set only grows; shrinking it needs a reason"
    assert len({r.instruction for r in records}) == len(records), "no duplicate questions"


def test_every_seed_record_passes_validation():
    pipeline = DatasetPipeline()
    pipeline.add_many(load(), strict=False)

    assert pipeline.rejected_count == 0, "a rejected seed record is a broken seed record"
    assert len(pipeline.records) == len(load())


def test_all_three_languages_are_covered():
    languages = {record.language for record in load()}

    assert languages == {"mr", "hi", "en"}


def test_the_seed_set_covers_the_categories_that_matter():
    categories = {record.category for record in load()}

    assert "identity" in categories
    assert "security_refusal" in categories
    assert "privacy_consent" in categories


def test_no_seed_response_claims_a_human_identity():
    for record in load():
        assert "मी माणूस आहे" not in record.response
        assert "I am human" not in record.response


def test_the_plan_still_says_there_is_not_enough_data():
    plan = plan_run(load())

    assert plan.records >= 18
    assert plan.ready is False, "eighteen records is a start, not a training set"
