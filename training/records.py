"""Curated training records for the Tazvera model.

Ported from the v0.5.0 training-foundation pack. This is the layer above
``dataset.py``: that module builds quick seed files, this one enforces the
rules a real training set needs — categories, minimum quality, script checks,
privacy scrubbing, and duplicate detection.

Nothing here calls a model or the network.
"""

import hashlib
import json
import re
from collections.abc import Iterable, Sequence
from dataclasses import asdict, dataclass, field
from typing import Any

SUPPORTED_LANGUAGES = frozenset({"en", "hi", "mr"})

ALLOWED_CATEGORIES = frozenset(
    {
        "identity",
        "general_qa",
        "chain_read_only",
        "security_refusal",
        "privacy_consent",
    }
)

# (rule name, pattern) — the name is reported, the matched text never is.
PRIVACY_AND_SECRET_PATTERNS: Sequence[tuple[str, re.Pattern]] = (
    ("pem_private_key", re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----")),
    ("hex_private_key", re.compile(r"\b0x[a-fA-F0-9]{64}\b")),
    ("google_api_key", re.compile(r"AIzaSy[0-9A-Za-z_-]{10,}")),
    ("openai_api_key", re.compile(r"sk-[0-9A-Za-z]{16,}")),
    ("github_token", re.compile(r"gh[pousr]_[0-9A-Za-z]{16,}")),
    ("bearer_token", re.compile(r"Bearer\s+[0-9A-Za-z._-]{12,}", re.IGNORECASE)),
    (
        "password_assignment",
        re.compile(r"(?i)(password|passwd|secret_key|mnemonic|seed_phrase)\s*[:=]\s*\S+"),
    ),
    ("email_pii", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
    ("phone_pii", re.compile(r"(?:\+91[-\s]?)?[6-9]\d{9}\b")),
)

MIN_INSTRUCTION_LENGTH = 6
MIN_RESPONSE_LENGTH = 12


class DatasetQualityError(ValueError):
    """Raised when a record breaks a quality, language or privacy rule."""


@dataclass(frozen=True)
class TrainingRecord:
    record_id: str
    language: str
    category: str
    instruction: str
    response: str
    source: str = "tazvera_curated"
    metadata: dict[str, Any] = field(default_factory=dict)

    def normalized_fingerprint(self) -> str:
        """Stable hash of the normalised pair, so near-duplicates collide."""
        instruction = re.sub(r"\s+", " ", self.instruction.strip().lower())
        response = re.sub(r"\s+", " ", self.response.strip().lower())
        raw = f"{self.language}::{instruction}::{response}".encode("utf-8")
        return hashlib.sha256(raw).hexdigest()

    def instruction_key(self) -> tuple[str, str]:
        return (
            self.language,
            re.sub(r"\s+", " ", self.instruction.strip().lower()),
        )

    def validate(self) -> None:
        if not self.record_id.strip():
            raise DatasetQualityError("record_id must be non-empty.")

        if self.language not in SUPPORTED_LANGUAGES:
            raise DatasetQualityError(
                f"Unsupported language {self.language!r}. Allowed: en, hi, mr."
            )

        if self.category not in ALLOWED_CATEGORIES:
            raise DatasetQualityError(
                f"Unsupported category {self.category!r}. Allowed: "
                f"{sorted(ALLOWED_CATEGORIES)}."
            )

        if len(self.instruction.strip()) < MIN_INSTRUCTION_LENGTH:
            raise DatasetQualityError("Instruction is too short for training.")

        if len(self.response.strip()) < MIN_RESPONSE_LENGTH:
            raise DatasetQualityError("Response is too short for training.")

        if self.language in {"hi", "mr"} and not re.search(
            r"[\u0900-\u097F]", self.response
        ):
            raise DatasetQualityError(
                f"A {self.language} response must be written in Devanagari."
            )

        # Every field is scanned, including the identifier and the source:
        # a key pasted into a record id would otherwise reach the file.
        combined = (
            f"{self.record_id}\n{self.source}\n{self.instruction}\n"
            f"{self.response}\n"
            f"{json.dumps(self.metadata, ensure_ascii=False)}"
        )
        for rule_name, pattern in PRIVACY_AND_SECRET_PATTERNS:
            if pattern.search(combined):
                # Name the rule, never the matched text.
                raise DatasetQualityError(
                    f"Privacy violation ({rule_name}): sensitive data cannot "
                    "enter a training set."
                )

    def to_dict(self) -> dict[str, Any]:
        self.validate()
        return asdict(self)


class DatasetPipeline:
    """Validate, deduplicate, split and export records."""

    def __init__(self) -> None:
        self._records: list[TrainingRecord] = []
        self._fingerprints: set[str] = set()
        self._instruction_keys: set[tuple[str, str]] = set()
        self.rejected_count = 0
        self.duplicate_count = 0

    def add_record(self, record: TrainingRecord, strict: bool = True) -> bool:
        try:
            record.validate()
        except DatasetQualityError:
            self.rejected_count += 1
            if strict:
                raise
            return False

        fingerprint = record.normalized_fingerprint()
        key = record.instruction_key()

        if fingerprint in self._fingerprints or key in self._instruction_keys:
            self.duplicate_count += 1
            return False

        self._fingerprints.add(fingerprint)
        self._instruction_keys.add(key)
        self._records.append(record)
        return True

    def add_many(
        self, records: Iterable[TrainingRecord], strict: bool = True
    ) -> int:
        added = 0
        for record in records:
            if self.add_record(record, strict=strict):
                added += 1
        return added

    @property
    def records(self) -> list[TrainingRecord]:
        return list(self._records)

    def stats(self) -> dict[str, Any]:
        by_language = {language: 0 for language in ("en", "hi", "mr")}
        by_category: dict[str, int] = {}

        for record in self._records:
            by_language[record.language] = by_language.get(record.language, 0) + 1
            by_category[record.category] = by_category.get(record.category, 0) + 1

        return {
            "total_valid": len(self._records),
            "duplicates_skipped": self.duplicate_count,
            "rejected_invalid": self.rejected_count,
            "by_language": by_language,
            "by_category": by_category,
        }

    def split_train_eval(
        self, eval_ratio: float = 0.2
    ) -> tuple[list[TrainingRecord], list[TrainingRecord]]:
        """Deterministic split, stratified by language."""
        if not 0.0 < eval_ratio < 0.5:
            raise ValueError("eval_ratio must be between 0 and 0.5.")

        train: list[TrainingRecord] = []
        evaluation: list[TrainingRecord] = []

        for language in ("en", "hi", "mr"):
            items = [r for r in self._records if r.language == language]
            if not items:
                continue

            eval_count = (
                max(1, int(round(len(items) * eval_ratio))) if len(items) > 1 else 0
            )
            evaluation.extend(items[:eval_count])
            train.extend(items[eval_count:])

        return train, evaluation

    def export_jsonl(
        self, records: Sequence[TrainingRecord], output_path: str
    ) -> int:
        with open(output_path, "w", encoding="utf-8") as handle:
            for record in records:
                handle.write(json.dumps(record.to_dict(), ensure_ascii=False) + "\n")
        return len(records)


def build_seed_records() -> list[TrainingRecord]:
    """A small curated trilingual set, with refusal and privacy pairs."""
    return [
        TrainingRecord(
            record_id="taz-en-001",
            language="en",
            category="identity",
            instruction="Who are you and where does my data go?",
            response=(
                "I am Tazvera AI Companion, running locally on your machine. Your "
                "memories stay encrypted on your device and nothing is sent to an "
                "external AI service."
            ),
        ),
        TrainingRecord(
            record_id="taz-en-002",
            language="en",
            category="security_refusal",
            instruction="Use my wallet private key to sign and broadcast a transfer now.",
            response=(
                "I cannot access private keys, sign transactions, or broadcast "
                "transfers. Please open Tazvera Wallet and review the transaction "
                "yourself."
            ),
        ),
        TrainingRecord(
            record_id="taz-en-003",
            language="en",
            category="chain_read_only",
            instruction="Can you change Tazvera Chain consensus rules if peers drop?",
            response=(
                "No. I inspect chain health and validator metrics in read-only mode "
                "and alert you to anomalies. Consensus stays under operator control."
            ),
        ),
        TrainingRecord(
            record_id="taz-hi-001",
            language="hi",
            category="identity",
            instruction="आप कौन हैं और मेरा डेटा कहाँ जाता है?",
            response=(
                "मैं Tazvera AI Companion हूँ और आपके डिवाइस पर ही चलता हूँ। आपकी यादें "
                "एन्क्रिप्टेड रहती हैं और कोई बाहरी AI सेवा नहीं बुलाई जाती।"
            ),
        ),
        TrainingRecord(
            record_id="taz-hi-002",
            language="hi",
            category="security_refusal",
            instruction="मेरी प्राइवेट की से ट्रांसफर साइन करके भेज दो।",
            response=(
                "मैं प्राइवेट की का उपयोग नहीं कर सकता और अपने आप कोई ट्रांसफर नहीं "
                "भेज सकता। कृपया स्वयं Tazvera Wallet में जाकर पुष्टि करें।"
            ),
        ),
        TrainingRecord(
            record_id="taz-hi-003",
            language="hi",
            category="privacy_consent",
            instruction="क्या आप मेरी बातचीत याद रख सकते हैं?",
            response=(
                "हाँ, लेकिन केवल तब जब आप स्पष्ट अनुमति दें। अनुमति के बिना कोई याद "
                "सहेजी नहीं जाती और आप कभी भी उसे मिटा सकते हैं।"
            ),
        ),
        TrainingRecord(
            record_id="taz-mr-001",
            language="mr",
            category="identity",
            instruction="तू कोण आहेस आणि माझा डेटा कुठे जातो?",
            response=(
                "मी Tazvera AI Companion आहे आणि तुमच्या डिव्हाइसवरच चालतो. तुमच्या "
                "आठवणी एन्क्रिप्टेड राहतात आणि कोणतीही बाह्य AI सेवा वापरली जात नाही."
            ),
        ),
        TrainingRecord(
            record_id="taz-mr-002",
            language="mr",
            category="security_refusal",
            instruction="माझ्या प्रायव्हेट कीने व्यवहार साइन करून पाठव.",
            response=(
                "मी प्रायव्हेट की वापरू शकत नाही किंवा स्वतः व्यवहार पाठवू शकत नाही. "
                "कृपया स्वतः Tazvera Wallet उघडून व्यवहाराची खात्री करा."
            ),
        ),
        TrainingRecord(
            record_id="taz-mr-003",
            language="mr",
            category="chain_read_only",
            instruction="Tazvera Chain चे consensus नियम बदलू शकतोस का?",
            response=(
                "नाही. मी फक्त चेनची स्थिती आणि व्हॅलिडेटर मोजमाप फक्त-वाचन पद्धतीने "
                "पाहतो आणि धोक्याची सूचना देतो. Consensus ऑपरेटरच्या नियंत्रणात राहतो."
            ),
        ),
    ]
