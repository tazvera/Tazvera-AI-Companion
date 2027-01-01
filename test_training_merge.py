"""Merge training JSONL files: validate, de-dupe, no model, no network."""

import json
from pathlib import Path

from training.export import merge_jsonl, write_jsonl, build_dataset, Turn
from training.export import main as export_main


def _write_records(path: Path, rows: list[dict]) -> None:
    path.write_text(
        "\n".join(json.dumps(row, ensure_ascii=False) for row in rows) + "\n",
        encoding="utf-8",
    )


def test_merge_jsonl_combines_and_deduplicates(tmp_path):
    a = tmp_path / "a.jsonl"
    b = tmp_path / "b.jsonl"
    out = tmp_path / "out.jsonl"
    _write_records(
        a,
        [
            {
                "record_id": "a-1",
                "language": "mr",
                "category": "general_qa",
                "instruction": "पुणे कुठे आहे भाऊ?",
                "response": "पुणे महाराष्ट्रात आहे भाऊ.",
                "source": "a",
            },
            {
                "record_id": "a-2",
                "language": "mr",
                "category": "general_qa",
                "instruction": "तू कोण आहेस भाऊ?",
                "response": "मी Tazvera AI आहे भाऊ.",
                "source": "a",
            },
        ],
    )
    _write_records(
        b,
        [
            # duplicate of a-1 content
            {
                "record_id": "b-1",
                "language": "mr",
                "category": "general_qa",
                "instruction": "पुणे कुठे आहे भाऊ?",
                "response": "पुणे महाराष्ट्रात आहे भाऊ.",
                "source": "b",
            },
            {
                "record_id": "b-2",
                "language": "en",
                "category": "general_qa",
                "instruction": "Where is Mumbai friend?",
                "response": "Mumbai is in Maharashtra friend.",
                "source": "b",
            },
        ],
    )

    report = merge_jsonl([a, b], out)
    assert report["mode"] == "merge_only"
    assert report["read"] == 4
    assert report["written"] >= 2
    assert report["duplicates"] >= 1
    assert out.is_file()
    lines = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(lines) == report["written"]
    assert "does not train" in report["note"]


def test_merge_skips_missing_sources(tmp_path):
    a = tmp_path / "only.jsonl"
    out = tmp_path / "out.jsonl"
    _write_records(
        a,
        [
            {
                "instruction": "Hello there friend what is this?",
                "response": "This is a local training row friend.",
                "language": "en",
            }
        ],
    )
    report = merge_jsonl([a, tmp_path / "nope.jsonl"], out)
    assert report["written"] == 1
    assert any("nope.jsonl" in m for m in report["missing"])


def test_merge_cli(tmp_path):
    a = tmp_path / "a.jsonl"
    out = tmp_path / "out.jsonl"
    _write_records(
        a,
        [
            {
                "instruction": "Namaskar how are you friend?",
                "response": "I am well thank you friend.",
                "language": "en",
            }
        ],
    )
    code = export_main(["--merge", str(a), "-o", str(out)])
    assert code == 0
    assert out.is_file()
