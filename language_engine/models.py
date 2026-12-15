"""Data contracts for Tazvera Universal Language Engine — Phase 2."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class DetectionMode(str, Enum):
    EXPLICIT_USER = "explicit_user"
    SINGLE_LANGUAGE = "single_language"
    CODE_MIXED = "code_mixed"
    NEEDS_CONFIRMATION = "needs_confirmation"


@dataclass(frozen=True)
class ScriptSpan:
    script: str
    text: str
    char_count: int
    inferred_language: str
    confidence: float


@dataclass(frozen=True)
class LanguageCandidate:
    language: str
    script: str
    confidence: float


@dataclass(frozen=True)
class LanguageDetectionResult:
    primary_language: str
    confidence: float
    raw_score: float
    mode: DetectionMode
    requires_user_confirmation: bool
    confirmation_prompt: Optional[str]
    secondary_languages: List[str] = field(default_factory=list)
    candidates: List[LanguageCandidate] = field(default_factory=list)
    script_spans: List[ScriptSpan] = field(default_factory=list)
    is_code_mixed: bool = False
    is_calibrated: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "primary_language": self.primary_language,
            "confidence": round(self.confidence, 4),
            "raw_score": round(self.raw_score, 4),
            "is_calibrated": self.is_calibrated,
            "mode": self.mode.value,
            "requires_user_confirmation": self.requires_user_confirmation,
            "confirmation_prompt": self.confirmation_prompt,
            "secondary_languages": list(self.secondary_languages),
            "is_code_mixed": self.is_code_mixed,
            "candidates": [
                {
                    "language": c.language,
                    "script": c.script,
                    "confidence": round(c.confidence, 4),
                }
                for c in self.candidates
            ],
            "script_spans": [
                {
                    "script": s.script,
                    "text": s.text,
                    "char_count": s.char_count,
                    "inferred_language": s.inferred_language,
                    "confidence": round(s.confidence, 4),
                }
                for s in self.script_spans
            ],
        }


@dataclass(frozen=True)
class VoiceLanguageHook:
    """Extensible contract for future local Whisper/STT audio language detection."""

    transcript: str
    acoustic_language_hint: Optional[str] = None
    acoustic_confidence: float = 0.0
    sample_rate_hz: int = 16000
