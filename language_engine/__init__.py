"""Tazvera Universal Language Engine — Phase 1 (Zero Conflict Standalone Package)."""

from language_engine.models import (
    DetectionMode,
    LanguageCandidate,
    LanguageDetectionResult,
    ScriptSpan,
    VoiceLanguageHook,
)
from language_engine.detector import UniversalLanguageEngine, detect_universal_language
from language_engine.brain_bridge import UniversalBrainContext, build_brain_language_context

__all__ = [
    "DetectionMode",
    "LanguageCandidate",
    "LanguageDetectionResult",
    "ScriptSpan",
    "VoiceLanguageHook",
    "UniversalLanguageEngine",
    "detect_universal_language",
    "UniversalBrainContext",
    "build_brain_language_context",
]
