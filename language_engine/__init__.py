"""Tazvera Universal Language Engine — Phase 2."""

from language_engine.models import (
    DetectionMode,
    LanguageCandidate,
    LanguageDetectionResult,
    ScriptSpan,
    VoiceLanguageHook,
)
from language_engine.calibration import CalibrationSample, EmpiricalConfidenceCalibrator
from language_engine.detector import UniversalLanguageEngine, detect_universal_language
from language_engine.evaluation import (
    LanguageEvalCase,
    build_20_language_eval_dataset,
    evaluate_and_calibrate,
)
from language_engine.brain_bridge import UniversalBrainContext, build_brain_language_context

__all__ = [
    "DetectionMode",
    "LanguageCandidate",
    "LanguageDetectionResult",
    "ScriptSpan",
    "VoiceLanguageHook",
    "CalibrationSample",
    "EmpiricalConfidenceCalibrator",
    "UniversalLanguageEngine",
    "detect_universal_language",
    "LanguageEvalCase",
    "build_20_language_eval_dataset",
    "evaluate_and_calibrate",
    "UniversalBrainContext",
    "build_brain_language_context",
]
