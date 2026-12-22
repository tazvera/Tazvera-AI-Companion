"""Merge the LoRA adapter into the base model, on a machine with a GPU.

This cannot run in the app's own sandbox: it needs torch and a GPU. It runs on
Colab, and it writes one folder that the next step turns into a GGUF.

    python training/merge_adapter.py --adapter ./adapter --out ./tazvera-merged

The base model is read from the adapter's own config, so the two cannot drift.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def read_base(adapter_dir: Path) -> str:
    """The base model the adapter was trained against, from its own config."""
    config = adapter_dir / "adapter_config.json"
    if not config.is_file():
        raise SystemExit(f"No adapter_config.json in {adapter_dir}")

    data = json.loads(config.read_text(encoding="utf-8"))
    base = data.get("base_model_name_or_path")
    if not base:
        raise SystemExit("The adapter config does not name a base model.")
    return base


def merge(adapter_dir: Path, out_dir: Path, base: str) -> None:
    import torch
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer

    if not torch.cuda.is_available():
        raise SystemExit("No GPU. This step needs one; run it on Colab.")

    tokenizer = AutoTokenizer.from_pretrained(base, trust_remote_code=True)
    model = AutoModelForCausalLM.from_pretrained(
        base, torch_dtype=torch.float16, device_map="auto", trust_remote_code=True
    )

    merged = PeftModel.from_pretrained(model, str(adapter_dir)).merge_and_unload()
    out_dir.mkdir(parents=True, exist_ok=True)
    merged.save_pretrained(str(out_dir), safe_serialization=True)
    tokenizer.save_pretrained(str(out_dir))

    print(f"merged into {out_dir}")
    print("next: python training/convert_to_gguf.py --model", out_dir)


def main() -> None:
    parser = argparse.ArgumentParser(description="Merge a LoRA adapter into its base model.")
    parser.add_argument("--adapter", default="adapter", help="folder with the adapter files")
    parser.add_argument("--out", default="tazvera-merged", help="where the merged model goes")
    parser.add_argument("--base", default="", help="override the base model name")
    args = parser.parse_args()

    adapter_dir = Path(args.adapter)
    base = args.base or read_base(adapter_dir)
    print(f"base model: {base}")
    merge(adapter_dir, Path(args.out), base)


if __name__ == "__main__":
    main()
