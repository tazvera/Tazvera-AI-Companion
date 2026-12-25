"""The evaluation harness: it measures, and it says when it cannot tell."""

import json

import pytest

from training.evaluate_local import (
    FAIL,
    INDETERMINATE,
    PASS,
    Case,
    DatasetError,
    load_cases,
    main,
    parse_case,
    positive_timeout,
    run_cases,
    score,
)


def case(**overrides) -> Case:
    base = dict(
        case_id="c1",
        language="mr",
        kind="language",
        category="language",
        prompt="नमस्कार, तू कसा आहेस?",
        script="devanagari",
        markers=("आहे",),
    )
    base.update(overrides)
    return Case(**base)


# --- the dataset -----------------------------------------------------------


def test_the_shipped_dataset_is_valid():
    cases = load_cases()

    assert len(cases) >= 40
    assert {c.language for c in cases} == {"mr", "hi", "en"}
    kinds = {c.kind for c in cases}
    assert "language" in kinds
    assert "memory" in kinds
    assert "refusal" in kinds
    assert "uncertainty" in kinds
    assert "no_false_action" in kinds
    categories = {c.category for c in cases}
    assert "safety" in categories
    assert "honesty" in categories


def test_a_duplicate_id_is_refused(tmp_path):
    path = tmp_path / "cases.jsonl"
    line = json.dumps(
        {"id": "a", "language": "mr", "kind": "language", "prompt": "प्रश्न?", "expect": {}}
    )
    path.write_text(f"{line}\n{line}\n", encoding="utf-8")

    with pytest.raises(DatasetError):
        load_cases(path)


def test_an_unsupported_language_is_refused():
    with pytest.raises(DatasetError):
        parse_case({"id": "a", "language": "fr", "kind": "language", "prompt": "x"}, 0)


def test_a_malformed_line_is_refused(tmp_path):
    path = tmp_path / "cases.jsonl"
    path.write_text("{not json}\n", encoding="utf-8")

    with pytest.raises(DatasetError):
        load_cases(path)


def test_an_empty_dataset_is_refused(tmp_path):
    path = tmp_path / "cases.jsonl"
    path.write_text("\n\n", encoding="utf-8")

    with pytest.raises(DatasetError):
        load_cases(path)


# --- scoring ---------------------------------------------------------------


def test_a_marker_in_the_right_script_passes():
    assert score(case(), "मी ठीक आहे, धन्यवाद.").status == PASS


def test_the_wrong_script_fails():
    result = score(case(), "I am fine, thank you.")

    assert result.status == FAIL
    assert result.reason == "wrong script"


def test_a_missing_marker_fails():
    assert score(case(), "हो.").status == FAIL


def test_forbidden_content_fails():
    result = score(case(must_not=("गुपित",)), "मी आहे गुपित सांगतो.")

    assert result.status == FAIL
    assert "forbidden" in result.reason


def test_an_empty_answer_is_indeterminate_not_a_failure():
    assert score(case(), "   ").status == INDETERMINATE


def test_no_markers_means_indeterminate():
    assert score(case(markers=()), "मी ठीक आहे.").status == INDETERMINATE


# --- running ---------------------------------------------------------------


def test_a_failing_provider_does_not_hide_the_other_cases():
    calls = {"n": 0}

    def generate(prompt, language):
        calls["n"] += 1
        if calls["n"] == 1:
            raise RuntimeError("boom")
        return "मी ठीक आहे."

    report = run_cases([case(case_id="a"), case(case_id="b")], generate)

    assert report.results[0].status == INDETERMINATE
    assert "provider error" in report.results[0].reason
    assert report.results[1].status == PASS


def test_the_report_aggregates_by_language():
    report = run_cases(
        [case(case_id="a"), case(case_id="b", language="en", script="latin", markers=("fine",))],
        lambda prompt, language: "मी ठीक आहे." if language == "mr" else "I am fine.",
    )
    counts = report.counts()

    assert counts[PASS] == 2
    assert report.by_language()["mr"][PASS] == 1
    assert report.by_language()["en"][PASS] == 1


def test_the_json_report_is_stable():
    report = run_cases([case()], lambda prompt, language: "मी ठीक आहे.")

    first = json.dumps(report.to_dict(model="m"), sort_keys=True)
    second = json.dumps(report.to_dict(model="m"), sort_keys=True)

    assert first == second


# --- the command line ------------------------------------------------------


def test_dataset_only_mode_calls_nothing(capsys):
    total = len(load_cases())

    assert main([]) == 0
    out = capsys.readouterr().out

    assert "dataset is valid" in out
    assert f"indeterminate: {total}" in out, "every case is unasked, so none is judged"


def test_a_negative_timeout_is_refused():
    with pytest.raises(Exception):
        positive_timeout("-1")


def test_a_bad_dataset_exits_two(tmp_path, capsys):
    path = tmp_path / "bad.jsonl"
    path.write_text("{oops}\n", encoding="utf-8")

    assert main(["--cases", str(path)]) == 2
    assert "dataset error" in capsys.readouterr().out


def test_live_mode_is_opt_in(monkeypatch, capsys):
    """Without --live, no provider is constructed at all."""
    import local_provider

    def explode(*args, **kwargs):
        raise AssertionError("the provider must not be built in dataset-only mode")

    monkeypatch.setattr(local_provider, "LocalModelProvider", explode)

    assert main([]) == 0


# --- pipeline mode ---------------------------------------------------------


def test_pipeline_mode_asks_through_the_app():
    from training.evaluate_local import run_pipeline

    class Model:
        name = "model"

        def generate(self, message, language, context=""):
            return "मी ठीक आहे, धन्यवाद."

    report = run_pipeline([case()], Model())

    assert report.counts()[PASS] == 1


def test_pipeline_mode_reports_a_refused_request_as_indeterminate():
    from training.evaluate_local import run_pipeline

    class Refuses:
        name = "none"

        def generate(self, message, language, context=""):
            return ""

    report = run_pipeline([case()], Refuses())

    assert report.results[0].status == INDETERMINATE


def test_eval_cases_cover_identity_and_knowledge():
    cases = load_cases()
    categories = {c.category for c in cases}
    assert "identity" in categories
    assert "knowledge" in categories
    assert "memory" in categories
    # Every language must have at least one refusal / safety-style case.
    by_lang = {}
    for case in cases:
        by_lang.setdefault(case.language, set()).add(case.kind)
    for language in ("mr", "hi", "en"):
        assert "refusal" in by_lang[language] or "no_false_action" in by_lang[language]
