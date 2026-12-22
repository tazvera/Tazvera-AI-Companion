"""The merge kit is honest: it exists, it parses, and it says what it cannot do."""

import ast
import re
from pathlib import Path

TRAINING = Path(__file__).resolve().parent / "training"
DOCS = Path(__file__).resolve().parent / "docs" / "MODEL.md"


def test_the_scripts_parse():
    for name in ("merge_adapter.py", "convert_to_gguf.py"):
        ast.parse((TRAINING / name).read_text(encoding="utf-8"))


def test_the_merge_reads_the_base_from_the_adapter():
    source = (TRAINING / "merge_adapter.py").read_text(encoding="utf-8")

    assert "adapter_config.json" in source
    assert "base_model_name_or_path" in source
    assert "merge_and_unload" in source


def test_the_merge_refuses_without_a_gpu():
    source = (TRAINING / "merge_adapter.py").read_text(encoding="utf-8")

    assert "torch.cuda.is_available()" in source
    assert "needs one" in source


def test_the_modelfile_names_a_model_and_rules():
    text = (TRAINING / "Modelfile").read_text(encoding="utf-8")

    # The file opens with a comment, so look for the FROM line rather than the
    # first character.
    assert re.search(r"^FROM \S+", text, re.M)
    assert "PARAMETER num_ctx" in text
    assert "Never invent a number" in text


def test_the_docs_say_what_it_is_not():
    text = DOCS.read_text(encoding="utf-8")

    assert "not a new model trained from nothing" in text
    assert "needs a GPU" in text or "need a GPU" in text
    assert "AI_MODEL=tazvera" in text
