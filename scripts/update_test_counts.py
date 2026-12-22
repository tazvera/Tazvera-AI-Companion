"""Keep the test count in the docs equal to the real one.

The number appears in README and in docs/STATUS.md, and it has drifted twice
already. This reads the count from pytest itself and rewrites both files, or
with --check says they are out of date without touching them.

It counts collected tests, so it never runs them.
"""

import argparse
import re
from datetime import date
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
README = ROOT / "README.md"
STATUS = ROOT / "docs" / "STATUS.md"

README_PATTERN = re.compile(r"^- (\d+) automated tests", re.MULTILINE)
STATUS_PATTERN = re.compile(r"(\d+) automated tests")


def collected_count() -> int:
    """How many tests pytest would run, without running them."""
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    output = (result.stdout + result.stderr).strip().splitlines()

    for line in reversed(output):
        match = re.search(r"(\d+) tests? collected", line)
        if match:
            return int(match.group(1))
        if re.fullmatch(r"\d+", line.strip()):
            return int(line.strip())

    raise RuntimeError("could not read a test count from pytest")


def rewrite(text: str, count: int, pattern: re.Pattern[str]) -> str:
    """Replace the number wherever the pattern matches, keeping the wording."""
    def replace(match: re.Match[str]) -> str:
        return match.group(0).replace(match.group(1), str(count), 1)

    return pattern.sub(replace, text)


def current(path: Path, pattern: re.Pattern[str]) -> int | None:
    match = pattern.search(path.read_text(encoding="utf-8"))
    return int(match.group(1)) if match else None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Keep the documented test count true.")
    parser.add_argument("--check", action="store_true", help="fail if the docs are stale")
    args = parser.parse_args(argv)

    count = collected_count()
    stale = []

    for path, pattern in ((README, README_PATTERN), (STATUS, STATUS_PATTERN)):
        documented = current(path, pattern)
        if documented == count:
            continue
        stale.append(f"{path.relative_to(ROOT)}: says {documented}, is {count}")
        if not args.check:
            path.write_text(
                rewrite(path.read_text(encoding="utf-8"), count, pattern),
                encoding="utf-8",
            )

    if not stale:
        print(f"test count is {count} everywhere.")
        return 0

    for line in stale:
        print(line)

    if args.check:
        print("run python scripts/update_test_counts.py to fix it.")
        return 1

    print(f"updated to {count}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
