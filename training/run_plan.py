"""What a training run would need, written down before anyone starts one.

The brain is not 100% because no Tazvera model has been trained. That is a
compute-and-data problem, not a code problem, and this module makes the gap
concrete: it counts what data exists, says what is still missing, and writes a
manifest a training run can consume.

It trains nothing and downloads nothing.
"""

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

from training.records import DatasetPipeline

MIN_RECORDS = 500
MIN_PER_LANGUAGE = 100


@dataclass
class RunPlan:
    records: int = 0
    by_language: dict[str, int] = field(default_factory=dict)
    blockers: list[str] = field(default_factory=list)
    ready: bool = False

    def to_dict(self) -> dict:
        return asdict(self)


def plan_run(records: list) -> RunPlan:
    """Say honestly whether there is enough data to train on."""
    pipeline = DatasetPipeline()
    pipeline.add_many(records, strict=False)

    by_language = {language: 0 for language in ("en", "hi", "mr")}
    for record in pipeline.records:
        by_language[record.language] = by_language.get(record.language, 0) + 1

    plan = RunPlan(records=len(pipeline.records), by_language=by_language)

    if plan.records < MIN_RECORDS:
        plan.blockers.append(
            f"only {plan.records} usable records; a first run needs about {MIN_RECORDS}"
        )

    for language, count in by_language.items():
        if count < MIN_PER_LANGUAGE:
            plan.blockers.append(
                f"{language}: {count} records; a balanced set needs about {MIN_PER_LANGUAGE}"
            )

    plan.blockers.append(
        "no training run has been done on a GPU; this machine has none"
    )
    plan.ready = not plan.blockers

    return plan


def write_manifest(plan: RunPlan, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(plan.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return path
