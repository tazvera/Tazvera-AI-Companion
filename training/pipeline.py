"""Prepare a fine-tuning workspace and write a verifiable manifest.

Ported from the v0.5.0 pack. This prepares data and configuration; it does not
train anything. The point is that a training run is reproducible and auditable:
every file is hashed, the split is deterministic, and the config refuses to
leave offline mode.
"""

import hashlib
import json
import sys
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

from training.records import DatasetPipeline, TrainingRecord, build_seed_records

MODEL_NAMESPACE = "tazvera-"
MANIFEST_NAME = "training_manifest.json"


class TrainingConfigError(ValueError):
    """Raised when a training configuration is unsafe or inconsistent."""


@dataclass(frozen=True)
class TrainingConfig:
    model_family_name: str = "tazvera-slm"
    version: str = "0.1.0-foundation"
    base_architecture: str = "causal-lm-lora"
    max_seq_length: int = 2048
    lora_rank: int = 16
    lora_alpha: int = 32
    learning_rate: float = 2e-4
    num_epochs: int = 3
    batch_size: int = 4
    seed: int = 42
    offline_only: bool = True

    def validate(self) -> None:
        if not self.model_family_name.startswith(MODEL_NAMESPACE):
            raise TrainingConfigError(
                f"The model name must use the {MODEL_NAMESPACE!r} namespace, so a "
                "base model is never presented as ours."
            )

        if self.offline_only is not True:
            raise TrainingConfigError(
                "offline_only must stay True: training may not call a network "
                "service."
            )

        if self.lora_rank <= 0 or self.lora_alpha <= 0:
            raise TrainingConfigError("LoRA rank and alpha must be positive.")

        if self.max_seq_length < 256:
            raise TrainingConfigError("max_seq_length must be at least 256.")

        if not 0 < self.learning_rate <= 1e-2:
            raise TrainingConfigError("learning_rate looks out of range.")

        if self.num_epochs <= 0 or self.batch_size <= 0:
            raise TrainingConfigError("Epochs and batch size must be positive.")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(8192), b""):
            digest.update(chunk)
    return digest.hexdigest()


@dataclass
class TrainingWorkspace:
    output_dir: Path
    config: TrainingConfig
    stats: dict
    files: dict[str, str]

    def manifest(self) -> dict:
        return {
            "sovereign_model": f"{self.config.model_family_name}:{self.config.version}",
            "created_at_utc": datetime.now(timezone.utc).isoformat(),
            "training_config": asdict(self.config),
            "dataset_stats": self.stats,
            "files": self.files,
            "note": (
                "Data and configuration only. No training was run and no model "
                "was produced by this step."
            ),
        }


def prepare_workspace(
    config: TrainingConfig,
    output_dir: str | Path,
    records: Sequence[TrainingRecord] | None = None,
    eval_ratio: float = 0.2,
) -> TrainingWorkspace:
    """Validate records, split them, write JSONL, and hash the result."""
    config.validate()

    pipeline = DatasetPipeline()
    pipeline.add_many(records if records is not None else build_seed_records())

    train, evaluation = pipeline.split_train_eval(eval_ratio=eval_ratio)
    if not train:
        raise TrainingConfigError("No training records survived validation.")

    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)

    train_path = directory / "train.jsonl"
    eval_path = directory / "eval.jsonl"

    pipeline.export_jsonl(train, str(train_path))
    pipeline.export_jsonl(evaluation, str(eval_path))

    workspace = TrainingWorkspace(
        output_dir=directory,
        config=config,
        stats=pipeline.stats(),
        files={
            "train.jsonl": sha256_file(train_path),
            "eval.jsonl": sha256_file(eval_path),
        },
    )

    (directory / MANIFEST_NAME).write_text(
        json.dumps(workspace.manifest(), indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    return workspace


def main(argv: Sequence[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    output_dir = arguments[0] if arguments else "datasets/sovereign_v1"

    workspace = prepare_workspace(TrainingConfig(), output_dir)

    print(f"Prepared {workspace.output_dir}")
    print(f"Records: {workspace.stats['total_valid']} valid, "
          f"{workspace.stats['duplicates_skipped']} duplicates skipped, "
          f"{workspace.stats['rejected_invalid']} rejected")
    print(f"Manifest: {workspace.output_dir / MANIFEST_NAME}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
