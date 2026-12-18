"""Conversations become training records, and secrets do not come with them."""

import json

from training.export import Turn, build_dataset, clean, load_turns, main, write_jsonl


def test_a_turn_becomes_a_record():
    pipeline = build_dataset([Turn("तू कोण आहेस ते सांग?", "मी तुझा सोबती आहे आणि माझं नाव ताजवेरा आहे.")])

    assert len(pipeline.records) == 1
    record = pipeline.records[0]
    assert record.language == "mr"
    assert record.instruction == "तू कोण आहेस ते सांग?"
    assert record.response == "मी तुझा सोबती आहे आणि माझं नाव ताजवेरा आहे."


def test_a_secret_in_the_turn_is_scrubbed():
    pipeline = build_dataset(
        [Turn("माझी key sk-abcdefghijklmnop1234 आहे का ते बघ", "हो, ती key आहे आणि ती सांभाळून ठेव.")]
    )

    record = pipeline.records[0]
    assert "sk-abcdefghijklmnop1234" not in record.instruction
    assert "***REDACTED***" in record.instruction


def test_a_phone_number_is_scrubbed():
    pipeline = build_dataset([Turn("माझा नंबर 9876543210 आहे का बघ", "नोंद ठेवली आहे आणि नंबर जपून ठेव.")])

    assert "9876543210" not in pipeline.records[0].instruction
    assert "[PHONE]" in pipeline.records[0].instruction


def test_a_duplicate_turn_is_kept_once():
    turn = Turn("तू कोण आहेस ते सांग?", "मी तुझा सोबती आहे आणि माझं नाव ताजवेरा आहे.")
    pipeline = build_dataset([turn, turn])

    assert len(pipeline.records) == 1
    assert pipeline.duplicate_count == 1


def test_an_empty_answer_is_rejected_not_crashing():
    pipeline = build_dataset([Turn("प्रश्न?", "   ")])

    assert pipeline.records == []
    assert pipeline.rejected_count == 1


def test_clean_collapses_whitespace():
    assert clean("  हॅलो   जग \n") == "हॅलो जग"


def test_turns_round_trip_through_jsonl(tmp_path):
    source = tmp_path / "turns.jsonl"
    source.write_text(
        "\n".join(
            [
                json.dumps({"instruction": "प्रश्न एक?", "response": "उत्तर एक."}),
                json.dumps({"instruction": "", "response": "उत्तर नाही"}),
                "not json at all",
            ]
        ),
        encoding="utf-8",
    )

    turns = load_turns(source)

    assert len(turns) == 1
    assert turns[0].instruction == "प्रश्न एक?"


def test_the_written_file_has_one_record_per_line(tmp_path):
    pipeline = build_dataset(
        [Turn("पहिला प्रश्न काय आहे?", "पहिलं उत्तर हे असं आहे भाई."), Turn("दुसरा प्रश्न काय आहे?", "दुसरं उत्तर वेगळं आहे भाई.")]
    )
    target = tmp_path / "out.jsonl"

    assert write_jsonl(pipeline.records, target) == 2

    lines = target.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 2
    assert json.loads(lines[0])["instruction"] == "पहिला प्रश्न काय आहे?"


def test_the_command_line_says_what_it_did(tmp_path, capsys):
    source = tmp_path / "in.jsonl"
    source.write_text(
        json.dumps({"instruction": "हा एक खरा प्रश्न आहे का?", "response": "हो, हे उत्तर पुरेसं लांब आहे."}), encoding="utf-8"
    )
    target = tmp_path / "out.jsonl"

    assert main([str(source), str(target)]) == 0
    assert target.is_file()
    assert "kept 1" in capsys.readouterr().out


def test_a_missing_file_is_a_clear_refusal(tmp_path):
    assert main([str(tmp_path / "nope.jsonl"), str(tmp_path / "out.jsonl")]) == 2
