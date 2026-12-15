"""
Empirical Confidence Calibration (`language_engine/calibration.py`).

Rule: Never claim a confidence score is calibrated without empirical evaluation evidence.
Uses Platt/Temperature-style logistic calibration + bin reliability fitted directly
from labeled EvaluationDataset outcomes.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, List, Sequence, Tuple


@dataclass(frozen=True)
class CalibrationSample:
    language: str
    raw_score: float
    is_correct: bool


@dataclass
class EmpiricalConfidenceCalibrator:
    """
    Maps raw heuristic scores [0.0, 1.0] into empirically calibrated probabilities
    based on observed accuracy on evaluation cases.
    """

    scale: float = 1.0
    bias: float = 0.0
    per_language_reliability: Dict[str, float] = field(default_factory=dict)
    is_fitted: bool = False
    sample_count: int = 0
    expected_calibration_error: float = 1.0

    def fit(self, samples: Sequence[CalibrationSample], epochs: int = 250, lr: float = 0.25) -> None:
        """Fits logistic calibration parameters on labeled evaluation outcomes."""
        if len(samples) < 5:
            raise ValueError("At least 5 evaluation samples are required to fit calibration.")

        w = 4.0
        b = -2.0
        n = float(len(samples))

        for _ in range(epochs):
            grad_w = 0.0
            grad_b = 0.0
            for s in samples:
                x = max(0.0, min(1.0, s.raw_score))
                y = 1.0 if s.is_correct else 0.0
                z = max(-20.0, min(20.0, w * x + b))
                pred = 1.0 / (1.0 + math.exp(-z))
                err = pred - y
                grad_w += err * x
                grad_b += err
            w -= lr * (grad_w / n)
            b -= lr * (grad_b / n)

        self.scale = w
        self.bias = b
        self.sample_count = len(samples)

        # Track per-language empirical accuracy cap (never claim 1.0 certainty)
        by_lang_correct: Dict[str, List[float]] = {}
        for s in samples:
            by_lang_correct.setdefault(s.language, []).append(1.0 if s.is_correct else 0.0)

        self.per_language_reliability = {
            lang: min(0.97, max(0.35, sum(vals) / len(vals)))
            for lang, vals in by_lang_correct.items()
        }
        self.is_fitted = True
        self.expected_calibration_error = self.compute_ece(samples)

    def calibrate(self, raw_score: float, language: str = "") -> Tuple[float, bool]:
        """
        Returns `(calibrated_confidence, is_calibrated)`.
        If calibrator has not been fitted on real evaluation results, returns raw score
        with `is_calibrated=False`.
        """
        clamped = max(0.0, min(1.0, raw_score))
        if not self.is_fitted:
            return clamped, False

        z = max(-20.0, min(20.0, self.scale * clamped + self.bias))
        prob = 1.0 / (1.0 + math.exp(-z))
        # Blend logistic probability with empirical language reliability, capped strictly below 0.98
        lang_rel = self.per_language_reliability.get(language, 0.85)
        blended = 0.70 * prob + 0.30 * lang_rel
        bounded = max(0.05, min(0.97, blended))
        return bounded, True

    def compute_ece(self, samples: Sequence[CalibrationSample], num_bins: int = 5) -> float:
        """Computes Expected Calibration Error (ECE) across probability bins."""
        if not samples:
            return 1.0
        bins: List[List[Tuple[float, float]]] = [[] for _ in range(num_bins)]
        for s in samples:
            conf, _ = self.calibrate(s.raw_score, s.language)
            idx = min(num_bins - 1, int(conf * num_bins))
            bins[idx].append((conf, 1.0 if s.is_correct else 0.0))

        total = float(len(samples))
        ece = 0.0
        for bucket in bins:
            if not bucket:
                continue
            avg_conf = sum(c for c, _ in bucket) / len(bucket)
            avg_acc = sum(y for _, y in bucket) / len(bucket)
            ece += (len(bucket) / total) * abs(avg_conf - avg_acc)
        return round(ece, 4)
