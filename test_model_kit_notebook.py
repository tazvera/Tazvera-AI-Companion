"""The notebook runs the two GPU steps, in order, and says what it is."""

import json
from pathlib import Path

NOTEBOOK = Path(__file__).resolve().parent / "training" / "Tazvera_Model_Kit.ipynb"


def load() -> dict:
    return json.loads(NOTEBOOK.read_text(encoding="utf-8"))


def code_cells() -> list[str]:
    return [
        "".join(cell["source"])
        for cell in load()["cells"]
        if cell["cell_type"] == "code"
    ]


def test_it_is_a_valid_notebook():
    data = load()

    assert data["nbformat"] == 4
    assert data["cells"]


def test_it_runs_the_two_gpu_steps_in_order():
    joined = "\n".join(code_cells())

    assert joined.index("merge_adapter.py") < joined.index("convert_to_gguf.py")


def test_it_asks_for_a_gpu_first():
    first = code_cells()[0]

    assert "nvidia-smi" in first


def test_it_installs_what_the_merge_needs():
    joined = "\n".join(code_cells())

    for package in ("torch", "transformers", "peft"):
        assert package in joined


def test_it_tells_the_truth_about_what_this_is():
    # Join the cells and flatten line breaks: a phrase can be split by wrapping.
    text = " ".join(
        "".join(cell["source"]) for cell in load()["cells"]
    )
    text = " ".join(text.split())

    assert "not a model trained from nothing" in text
    assert "AI_MODEL=tazvera" in text
