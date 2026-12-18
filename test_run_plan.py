"""The gap between this code and a trained model, counted honestly."""

from training.records import TrainingRecord
from training.run_plan import MIN_PER_LANGUAGE, MIN_RECORDS, plan_run, write_manifest


def record(index: int, language: str = "mr") -> TrainingRecord:
    return TrainingRecord(
        record_id=f"r{index}",
        language=language,
        category="general_qa",
        instruction=f"हा प्रश्न क्रमांक {index} आहे का भाई?",
        response=f"हे उत्तर क्रमांक {index} आहे आणि ते पुरेसं लांब आहे.",
    )


def test_an_empty_set_is_not_ready_and_says_why():
    plan = plan_run([])

    assert plan.ready is False
    assert plan.records == 0
    assert any("usable records" in blocker for blocker in plan.blockers)


def test_a_small_set_is_not_ready():
    plan = plan_run([record(i) for i in range(10)])

    assert plan.ready is False
    assert plan.records == 10


def test_the_language_gap_is_named():
    plan = plan_run([record(i) for i in range(MIN_RECORDS)])

    assert plan.by_language["mr"] == MIN_RECORDS
    assert plan.by_language["hi"] == 0
    assert any("hi:" in blocker for blocker in plan.blockers)


def test_the_hardware_blocker_is_always_stated():
    plan = plan_run([record(i) for i in range(MIN_RECORDS)])

    assert any("GPU" in blocker for blocker in plan.blockers)


def test_a_full_set_still_carries_the_honest_blocker():
    records = []
    for index in range(MIN_PER_LANGUAGE):
        for language in ("mr", "hi", "en"):
            records.append(record(index, language))

    plan = plan_run(records)

    assert plan.by_language == {"mr": MIN_PER_LANGUAGE, "hi": MIN_PER_LANGUAGE, "en": MIN_PER_LANGUAGE}
    assert plan.ready is False, "no GPU has run a training job"
    assert any("GPU" in blocker for blocker in plan.blockers)


def test_the_manifest_is_written(tmp_path):
    path = write_manifest(plan_run([record(1)]), tmp_path / "run.json")

    assert path.is_file()
    assert '"records"' in path.read_text(encoding="utf-8")
