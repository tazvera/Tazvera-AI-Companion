"""The documented test count must match the real one."""

import importlib.util
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent / "scripts" / "update_test_counts.py"


def load_module():
    spec = importlib.util.spec_from_file_location("update_test_counts", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_number_is_replaced_and_the_wording_kept():
    module = load_module()

    assert (
        module.rewrite("- 830 automated tests", 884, module.README_PATTERN)
        == "- 884 automated tests"
    )
    assert (
        module.rewrite("tested: 830 automated tests, a server", 884, module.STATUS_PATTERN)
        == "tested: 884 automated tests, a server"
    )


def test_the_current_number_is_read_back():
    module = load_module()
    text = "- 884 automated tests and a workflow"
    match = module.README_PATTERN.search(text)

    assert match is not None
    assert int(match.group(1)) == 884


def test_the_count_comes_from_pytest_without_running_it():
    module = load_module()

    assert module.collected_count() > 0


def test_the_docs_are_not_stale_right_now():
    """This is the check CI runs; if it fails, run the script."""
    module = load_module()

    count = module.collected_count()
    assert module.current(module.README, module.README_PATTERN) == count
    assert module.current(module.STATUS, module.STATUS_PATTERN) == count
