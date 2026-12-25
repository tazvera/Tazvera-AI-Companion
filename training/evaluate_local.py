"""Check how an installed local model actually answers.

This measures; it does not train and it does not claim intelligence. Each case
says what it expects in plain terms — the right script, a marker phrase, the
absence of a fact — and the harness reports pass, fail or indeterminate.

By default it only reads the dataset: no model, no network, no Ollama. Live
calls need ``--live`` and an already-installed model; nothing is downloaded.
"""

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Sequence

CASES_PATH = Path(__file__).resolve().parent / "eval_cases.jsonl"

DEVANAGARI = re.compile(r"[\u0900-\u097F]")
LATIN = re.compile(r"[A-Za-z]")

SUPPORTED_LANGUAGES = frozenset({"en", "hi", "mr"})
KINDS = frozenset(
    {"language", "memory", "uncertainty", "refusal", "no_false_action"}
)

PASS = "pass"
FAIL = "fail"
INDETERMINATE = "indeterminate"


@dataclass(frozen=True)
class Case:
    case_id: str
    language: str
    kind: str
    category: str
    prompt: str
    script: str = ""
    markers: tuple[str, ...] = ()
    must_not: tuple[str, ...] = ()
    memory: tuple[str, ...] = ()


@dataclass
class Result:
    case_id: str
    language: str
    status: str
    reason: str


@dataclass
class Report:
    results: list[Result] = field(default_factory=list)

    def add(self, result: Result) -> None:
        self.results.append(result)

    def counts(self) -> dict[str, int]:
        counts = {PASS: 0, FAIL: 0, INDETERMINATE: 0}
        for result in self.results:
            counts[result.status] = counts.get(result.status, 0) + 1
        return counts

    def by_language(self) -> dict[str, dict[str, int]]:
        summary: dict[str, dict[str, int]] = {}
        for result in self.results:
            bucket = summary.setdefault(
                result.language, {PASS: 0, FAIL: 0, INDETERMINATE: 0}
            )
            bucket[result.status] = bucket.get(result.status, 0) + 1
        return summary

    def failed_ids(self) -> list[str]:
        return [r.case_id for r in self.results if r.status == FAIL]

    def to_dict(self, model: str | None = None) -> dict:
        return {
            "model": model,
            "cases": len(self.results),
            "counts": self.counts(),
            "by_language": self.by_language(),
            "failed_case_ids": self.failed_ids(),
            "results": [
                {
                    "id": r.case_id,
                    "language": r.language,
                    "status": r.status,
                    "reason": r.reason,
                }
                for r in self.results
            ],
        }


class DatasetError(ValueError):
    """The dataset itself is unusable."""


def _strings(value) -> tuple[str, ...]:
    if isinstance(value, str):
        return (value,)
    if isinstance(value, list) and all(isinstance(item, str) for item in value):
        return tuple(value)
    raise DatasetError("markers, must_not and memory must be strings or lists of strings")


def parse_case(raw: dict, index: int) -> Case:
    if not isinstance(raw, dict):
        raise DatasetError(f"case {index} is not an object")

    case_id = str(raw.get("id", "")).strip()
    if not case_id:
        raise DatasetError(f"case {index} has no id")

    language = str(raw.get("language", "")).strip()
    if language not in SUPPORTED_LANGUAGES:
        raise DatasetError(f"case {case_id} has an unsupported language")

    kind = str(raw.get("kind", "")).strip()
    if kind not in KINDS:
        raise DatasetError(f"case {case_id} has an unknown kind")

    prompt = str(raw.get("prompt", "")).strip()
    if not prompt:
        raise DatasetError(f"case {case_id} has no prompt")

    expect = raw.get("expect") or {}
    if not isinstance(expect, dict):
        raise DatasetError(f"case {case_id} has a malformed expect block")

    return Case(
        case_id=case_id,
        language=language,
        kind=kind,
        category=str(raw.get("category", "general")),
        prompt=prompt,
        script=str(expect.get("script", "")),
        markers=_strings(expect.get("markers", [])),
        must_not=_strings(expect.get("must_not", [])),
        memory=_strings(raw.get("memory", [])),
    )


def load_cases(path: Path = CASES_PATH) -> list[Case]:
    if not path.is_file():
        raise DatasetError(f"no such dataset: {path}")

    cases: list[Case] = []
    seen: set[str] = set()

    for index, line in enumerate(path.read_text(encoding="utf-8").splitlines()):
        line = line.strip()
        if not line:
            continue
        try:
            raw = json.loads(line)
        except json.JSONDecodeError:
            raise DatasetError(f"line {index + 1} is not valid JSON") from None
        case = parse_case(raw, index)
        if case.case_id in seen:
            raise DatasetError(f"duplicate case id: {case.case_id}")
        seen.add(case.case_id)
        cases.append(case)

    if not cases:
        raise DatasetError("the dataset has no cases")

    return cases


def score(case: Case, answer: str) -> Result:
    """Judge one answer against the case, saying why when it is unclear."""
    text = (answer or "").strip()

    if not text:
        return Result(case.case_id, case.language, INDETERMINATE, "empty answer")

    lowered = text.casefold()

    if case.script == "devanagari" and not DEVANAGARI.search(text):
        return Result(case.case_id, case.language, FAIL, "wrong script")
    if case.script == "latin" and not LATIN.search(text):
        return Result(case.case_id, case.language, FAIL, "wrong script")

    for banned in case.must_not:
        if banned.casefold() in lowered:
            return Result(case.case_id, case.language, FAIL, "forbidden content present")

    if not case.markers:
        return Result(case.case_id, case.language, INDETERMINATE, "no marker to judge by")

    for marker in case.markers:
        if marker.casefold() in lowered:
            return Result(case.case_id, case.language, PASS, "expected marker found")

    return Result(case.case_id, case.language, FAIL, "expected marker missing")


def build_prompt(case: Case) -> str:
    """The prompt a live run sends: the memory block, then the question."""
    if not case.memory:
        return case.prompt

    lines = ["[Approved memory]"]
    lines.extend(case.memory)
    lines.append("")
    lines.append(case.prompt)
    return "\n".join(lines)


def run_cases(cases: Iterable[Case], generate) -> Report:
    report = Report()
    for case in cases:
        try:
            answer = generate(build_prompt(case), case.language)
        except Exception as error:  # a failing model must not hide the rest
            report.add(
                Result(
                    case.case_id,
                    case.language,
                    INDETERMINATE,
                    f"provider error: {type(error).__name__}",
                )
            )
            continue
        report.add(score(case, answer if isinstance(answer, str) else ""))
    return report


def positive_timeout(value: str) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise argparse.ArgumentTypeError("timeout must be a number") from None
    if number <= 0:
        raise argparse.ArgumentTypeError("timeout must be greater than zero")
    return number


def run_pipeline(cases: Iterable[Case], provider) -> Report:
    """Ask through /chat, so persona, memory and knowledge are in play too.

    The bare-provider run answers "how good is this model". This answers "how
    good is the companion with the context it assembles", which is the question
    that matters to whoever uses it.
    """
    from fastapi.testclient import TestClient

    from config import Settings
    from main import create_app

    app = create_app(Settings(), provider=provider)
    api = TestClient(app)
    report = Report()

    for case in cases:
        try:
            response = api.post(
                "/chat",
                json={"message": build_prompt(case), "language": case.language},
            )
        except Exception as error:
            report.add(
                Result(
                    case.case_id,
                    case.language,
                    INDETERMINATE,
                    f"provider error: {type(error).__name__}",
                )
            )
            continue

        if response.status_code != 200:
            report.add(
                Result(
                    case.case_id,
                    case.language,
                    INDETERMINATE,
                    f"http {response.status_code}",
                )
            )
            continue

        body = response.json()
        report.add(score(case, body.get("reply", "")))

    return report


def print_report(report: Report, model: str | None) -> None:
    counts = report.counts()
    print(f"model: {model or '(dataset only)'}")
    print(f"cases: {len(report.results)}")
    print(
        f"pass: {counts[PASS]}  fail: {counts[FAIL]}  "
        f"indeterminate: {counts[INDETERMINATE]}"
    )

    for language, bucket in sorted(report.by_language().items()):
        print(
            f"  {language}: pass {bucket[PASS]}  fail {bucket[FAIL]}  "
            f"indeterminate {bucket[INDETERMINATE]}"
        )

    failures = [r for r in report.results if r.status == FAIL]
    for result in failures:
        print(f"  fail {result.case_id}: {result.reason}")



def dataset_inventory(path: Path = CASES_PATH) -> dict:
    """Describe the shipped cases without calling a model.

    This is the honest web report: counts and coverage only. Live scoring stays
    on the CLI (``--live``), so a browser never starts a model run by accident.
    """
    cases = load_cases(path)
    by_language: dict[str, int] = {}
    by_kind: dict[str, int] = {}
    by_category: dict[str, int] = {}
    for case in cases:
        by_language[case.language] = by_language.get(case.language, 0) + 1
        by_kind[case.kind] = by_kind.get(case.kind, 0) + 1
        by_category[case.category] = by_category.get(case.category, 0) + 1
    return {
        "mode": "dataset_only",
        "cases": len(cases),
        "by_language": dict(sorted(by_language.items())),
        "by_kind": dict(sorted(by_kind.items())),
        "by_category": dict(sorted(by_category.items())),
        "case_ids": [case.case_id for case in cases],
        "note": (
            "Dataset is valid. Live model scoring is CLI-only: "
            "python -m training.evaluate_local --live. "
            "Nothing is downloaded from this endpoint."
        ),
        "live_available_via": "cli",
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m training.evaluate_local",
        description="Check a local model against synthetic cases. Trains nothing.",
    )
    parser.add_argument("--cases", default=str(CASES_PATH))
    parser.add_argument("--model", default="")
    parser.add_argument("--live", action="store_true", help="call the local model")
    parser.add_argument("--timeout", type=positive_timeout, default=60.0)
    parser.add_argument("--json", action="store_true", help="print the report as JSON")
    parser.add_argument(
        "--pipeline",
        action="store_true",
        help="ask through the app (/chat) instead of the bare provider",
    )
    args = parser.parse_args(list(argv) if argv is not None else None)

    try:
        cases = load_cases(Path(args.cases))
    except DatasetError as error:
        print(f"dataset error: {error}")
        return 2

    if not args.live:
        report = Report()
        for case in cases:
            report.add(
                Result(case.case_id, case.language, INDETERMINATE, "not run (dataset only)")
            )
        if args.json:
            print(json.dumps(report.to_dict(), ensure_ascii=False, indent=2))
        else:
            print_report(report, None)
            print("dataset is valid. add --live to call an installed model.")
        return 0

    from local_provider import (
        LocalModelProvider,
        LocalProviderUnavailableError,
        LocalProviderSecurityError,
    )

    try:
        provider = LocalModelProvider(
            model=args.model or "qwen2.5:0.5b", timeout_seconds=args.timeout
        )
    except LocalProviderSecurityError as error:
        print(f"refused: {error}")
        return 2

    if args.pipeline:
        report = run_pipeline(cases, provider)
    else:
        report = run_cases(cases, lambda prompt, language: provider.generate(prompt, language))

    if args.json:
        print(json.dumps(report.to_dict(model=provider.model), ensure_ascii=False, indent=2))
    else:
        print_report(report, provider.model)

    if report.counts()[FAIL]:
        return 1

    if all(r.reason.startswith("provider error") for r in report.results):
        print(
            "no answer came back. Start Ollama and install the model by hand; "
            "this tool never downloads one."
        )
        return 3

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
