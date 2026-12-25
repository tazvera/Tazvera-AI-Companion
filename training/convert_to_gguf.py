"""Turn the merged model into a GGUF file that Ollama can load.

Runs on Colab, next to llama.cpp. It calls the converter that ships with
llama.cpp rather than reimplementing it.

    python training/convert_to_gguf.py --model ./tazvera-merged --quant q4_k_m
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

LLAMA_CPP = "https://github.com/ggerganov/llama.cpp"


def run(command: list[str]) -> None:
    print(" ".join(command))
    result = subprocess.run(command, check=False)
    if result.returncode != 0:
        raise SystemExit(f"failed: {' '.join(command)}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Convert a merged model to GGUF.")
    parser.add_argument("--model", default="tazvera-merged")
    parser.add_argument("--quant", default="q4_k_m", help="quantisation, or 'none'")
    parser.add_argument("--llama-cpp", default="llama.cpp")
    args = parser.parse_args()

    model = Path(args.model)
    if not model.is_dir():
        raise SystemExit(f"No merged model at {model}. Run merge_adapter.py first.")

    llama = Path(args.llama_cpp)
    if not llama.is_dir():
        run(["git", "clone", "--depth", "1", LLAMA_CPP, str(llama)])
    run([sys.executable, "-m", "pip", "install", "-q", "-r", str(llama / "requirements.txt")])

    out = model.with_suffix(".f16.gguf")
    run([
        sys.executable, str(llama / "convert_hf_to_gguf.py"),
        str(model), "--outfile", str(out), "--outtype", "f16",
    ])

    if args.quant != "none":
        # Quantise with llama.cpp's own tool: the Python converter cannot quantise.
        build = llama / "build"
        run([
            "cmake", "-S", str(llama), "-B", str(build),
            "-DGGML_CUDA=OFF",
            "-DLLAMA_BUILD_TESTS=OFF",
            "-DLLAMA_BUILD_EXAMPLES=ON",
        ])
        run([
            "cmake", "--build", str(build), "--config", "Release",
            "--target", "llama-quantize", "llama-cli", "-j", "2",
        ])

        quantizer = build / "bin" / "llama-quantize"
        quant_type = args.quant.upper()
        quantized = model.with_suffix(f".{args.quant}.gguf")
        run([str(quantizer), str(out), str(quantized), quant_type])
        print(f"quantized model: {quantized}")

    print("done. import it with: ollama create tazvera -f training/Modelfile")


if __name__ == "__main__":
    main()
