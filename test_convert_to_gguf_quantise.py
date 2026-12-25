"""The quantise step uses llama.cpp's own tool, not the Python converter."""

from pathlib import Path

CONVERTER = Path(__file__).resolve().parent / "training" / "convert_to_gguf.py"


def text() -> str:
    return CONVERTER.read_text(encoding="utf-8")


def test_the_python_converter_is_not_asked_to_quantise():
    assert '"llama_cpp.convert"' not in text()


def test_llama_quantize_is_built_and_called():
    source = text()

    assert '"llama-quantize"' in source
    assert "quant_type = args.quant.upper()" in source
    assert 'build / "bin" / "llama-quantize"' in source


def test_the_f16_file_is_kept_for_the_check():
    source = text()

    assert "quantized = model.with_suffix" in source
    assert "out.unlink" not in source
