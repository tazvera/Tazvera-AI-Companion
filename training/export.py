"""Turn approved conversations into records a training run can use.

This is the step between "the companion answered something" and "the model
could learn from it". It does not train anything and it does not call a model:
it takes question/answer pairs, scrubs them, and hands them to the same
validator the curated set goes through.

Nothing leaves this machine, and nothing is written unless asked for.
"""

import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Sequence

from redact import redact_pii, redact_secrets
from training.records import DatasetPipeline, TrainingRecord

DEFAULT_CATEGORY = "general_qa"


@dataclass(frozen=True)
class Turn:
    """One exchange, as it happened."""

    instruction: str
    response: str
    language: str = "mr"
    category: str = DEFAULT_CATEGORY


def clean(text: str) -> str:
    """Remove secrets first, then contact details, then tidy whitespace."""
    scrubbed = redact_pii(redact_secrets(text or ""))
    return " ".join(scrubbed.split())


def to_record(turn: Turn, index: int, source: str = "conversation") -> TrainingRecord:
    return TrainingRecord(
        record_id=f"{source}-{index:04d}",
        language=turn.language,
        category=turn.category,
        instruction=clean(turn.instruction),
        response=clean(turn.response),
        source=source,
        metadata={"from": "exported_conversation"},
    )


def build_dataset(
    turns: Iterable[Turn],
    source: str = "conversation",
) -> DatasetPipeline:
    """Validate, scrub and de-duplicate a batch of turns."""
    pipeline = DatasetPipeline()

    for index, turn in enumerate(turns):
        try:
            record = to_record(turn, index, source=source)
        except TypeError:
            continue
        pipeline.add_record(record, strict=False)

    return pipeline


def load_turns(path: Path) -> list[Turn]:
    """Read a JSONL file of {"instruction", "response", "language"} objects."""
    turns: list[Turn] = []

    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            raw = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(raw, dict):
            continue
        instruction = str(raw.get("instruction", "")).strip()
        response = str(raw.get("response", "")).strip()
        if not instruction or not response:
            continue
        turns.append(
            Turn(
                instruction=instruction,
                response=response,
                language=str(raw.get("language", "mr")),
                category=str(raw.get("category", DEFAULT_CATEGORY)),
            )
        )

    return turns


def write_jsonl(records: Sequence[TrainingRecord], path: Path) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(
                json.dumps(
                    {
                        "record_id": record.record_id,
                        "language": record.language,
                        "category": record.category,
                        "instruction": record.instruction,
                        "response": record.response,
                        "source": record.source,
                    },
                    ensure_ascii=False,
                )
                + "\n"
            )
    return len(records)



def turns_from_thread(
    thread: Sequence[object],
    language: str = "mr",
    category: str = DEFAULT_CATEGORY,
) -> list[Turn]:
    """Pair user → assistant messages into training turns.

    A lone user message with no answer is skipped. Roles other than user/
    assistant are ignored. The text is not scrubbed here; ``to_record`` does that.
    """
    pending_user: str | None = None
    paired: list[Turn] = []
    lang = (language or "mr").strip() or "mr"

    for item in thread:
        role = getattr(item, "role", None) or (item.get("role") if isinstance(item, dict) else None)
        text = getattr(item, "text", None) or (item.get("text") if isinstance(item, dict) else None)
        if not isinstance(role, str) or not isinstance(text, str):
            continue
        text = text.strip()
        if not text:
            continue
        if role == "user":
            pending_user = text
            continue
        if role == "assistant" and pending_user:
            paired.append(
                Turn(
                    instruction=pending_user,
                    response=text,
                    language=lang,
                    category=category,
                )
            )
            pending_user = None
    return paired


def export_thread_records(
    thread: Sequence[object],
    language: str = "mr",
    source: str = "conversation",
) -> list[TrainingRecord]:
    """Scrub, validate and return training records for one session thread."""
    turns = turns_from_thread(thread, language=language)
    pipeline = build_dataset(turns, source=source)
    return list(pipeline.records)


def main(argv: Sequence[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) != 2:
        print("usage: python -m training.export <turns.jsonl> <out.jsonl>")
        return 2

    source, target = Path(args[0]), Path(args[1])
    if not source.is_file():
        print(f"no such file: {source}")
        return 2

    pipeline = build_dataset(load_turns(source))
    written = write_jsonl(pipeline.records, target)
    print(f"kept {written}, rejected {pipeline.rejected_count}, duplicates {pipeline.duplicate_count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
