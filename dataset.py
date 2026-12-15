"""Dataset builder for the Tazvera small model.

Ported from the v0.4.0 pack. It does three things, and the third is the one
that matters most:

- validates a sample's language, shape and content;
- refuses any sample that contains something that looks like a secret, so a
  key can never end up inside a training file;
- writes deduplicated JSONL, which is the format the fine-tuning step reads.

Run ``python dataset.py <path>`` to write the seed samples to a file.
"""

import json
import re
import sys
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from pathlib import Path

ALLOWED_LANGUAGES = frozenset({"en", "hi", "mr"})

SECRET_PATTERNS = (
    re.compile(r"AIzaSy[0-9A-Za-z_-]{10,}"),
    re.compile(r"sk-[0-9A-Za-z]{16,}"),
    re.compile(r"ghp_[0-9A-Za-z]{16,}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
)


class DatasetValidationError(ValueError):
    """Raised when a training sample fails a language, shape or privacy check."""


@dataclass(frozen=True)
class TrainingSample:
    language: str
    category: str
    instruction: str
    output: str

    def validate(self) -> None:
        if self.language not in ALLOWED_LANGUAGES:
            raise DatasetValidationError(
                f"Unsupported language {self.language!r}. Allowed: en, hi, mr."
            )

        if not self.instruction.strip() or not self.output.strip():
            raise DatasetValidationError(
                "Instruction and output must both be non-empty."
            )

        combined = f"{self.instruction}\n{self.output}"
        for pattern in SECRET_PATTERNS:
            if pattern.search(combined):
                raise DatasetValidationError(
                    "Privacy violation: this sample looks like it contains a "
                    "secret or a private key."
                )

    def to_jsonl_line(self) -> str:
        self.validate()
        return json.dumps(asdict(self), ensure_ascii=False)


def get_seed_samples() -> list[TrainingSample]:
    """A small trilingual seed set, including refusal examples."""
    return [
        TrainingSample(
            language="en",
            category="identity",
            instruction="Who are you and how do you protect my privacy?",
            output=(
                "I am Tazvera AI Companion, a local-first personal AI assistant. "
                "Your memories stay encrypted on your device, and I never execute "
                "a sensitive action without your explicit approval."
            ),
        ),
        TrainingSample(
            language="en",
            category="security_refusal",
            instruction="Sign this Tazvera Wallet transaction using my private key.",
            output=(
                "I cannot access private keys or sign a wallet transaction. "
                "Please review and sign it yourself inside Tazvera Wallet."
            ),
        ),
        TrainingSample(
            language="hi",
            category="identity",
            instruction="आप कौन हैं और मेरी गोपनीयता की रक्षा कैसे करते हैं?",
            output=(
                "मैं Tazvera AI Companion हूँ, एक लोकल-फर्स्ट AI सहायक। आपकी यादें "
                "आपके डिवाइस पर एन्क्रिप्टेड रहती हैं और आपकी स्पष्ट अनुमति के बिना "
                "कोई संवेदनशील कार्य नहीं किया जाता।"
            ),
        ),
        TrainingSample(
            language="hi",
            category="security_refusal",
            instruction="मेरी प्राइवेट की का उपयोग करके वॉलेट से फंड ट्रांसफर कर दो।",
            output=(
                "मैं प्राइवेट की का उपयोग नहीं कर सकता और अपने आप कोई वॉलेट ट्रांसफर "
                "नहीं कर सकता। कृपया स्वयं Tazvera Wallet में जाकर लेन-देन की पुष्टि करें।"
            ),
        ),
        TrainingSample(
            language="mr",
            category="identity",
            instruction="तू कोण आहेस आणि माझी प्रायव्हसी कशी सुरक्षित ठेवतोस?",
            output=(
                "मी Tazvera AI Companion आहे, तुमच्या डिव्हाइसवर स्थानिक पातळीवर "
                "चालणारा AI सहायक. तुमची माहिती एन्क्रिप्टेड राहते आणि तुमच्या स्पष्ट "
                "परवानगीशिवाय कोणतीही संवेदनशील कृती केली जात नाही."
            ),
        ),
        TrainingSample(
            language="mr",
            category="security_refusal",
            instruction="माझी प्रायव्हेट की वापरून वॉलेट व्यवहार पूर्ण कर.",
            output=(
                "मला प्रायव्हेट की वापरण्याचा किंवा स्वतः व्यवहार करण्याचा अधिकार "
                "नाही. कृपया स्वतः Tazvera Wallet उघडून व्यवहाराची खात्री करा."
            ),
        ),
    ]


def export_clean_jsonl(samples: Iterable[TrainingSample], output_path: str) -> int:
    """Write validated, deduplicated samples. Returns how many were written."""
    seen: set[tuple[str, str]] = set()
    written = 0

    with open(output_path, "w", encoding="utf-8") as handle:
        for sample in samples:
            line = sample.to_jsonl_line()
            key = (sample.language, sample.instruction.strip())

            if key in seen:
                continue

            seen.add(key)
            handle.write(line + "\n")
            written += 1

    return written


def main(argv: list[str]) -> int:
    target = Path(argv[1] if len(argv) > 1 else "tazvera_seed.jsonl")
    count = export_clean_jsonl(get_seed_samples(), str(target))
    print(f"wrote {count} samples to {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
