"""
Comprehensive Unit, Calibration, Accuracy & Security Tests for:
Universal Language Engine — Phase 2: Multilingual Accuracy & Confidence Calibration.
"""

from __future__ import annotations

import ast
import os
import unittest

from language_engine import (
    DetectionMode,
    EmpiricalConfidenceCalibrator,
    LanguageEvalCase,
    UniversalLanguageEngine,
    VoiceLanguageHook,
    build_20_language_eval_dataset,
    build_brain_language_context,
    evaluate_and_calibrate,
)
from language_engine.profiles import CORE_20_LANGUAGES


class TestUniversalLanguagePhase2(unittest.TestCase):
    def test_01_all_20_languages_evaluated_with_precision_recall_accuracy(self):
        report, calibrator = evaluate_and_calibrate()
        self.assertEqual(report["languages_evaluated"], 20)
        self.assertGreaterEqual(report["overall_accuracy"], 0.90)
        self.assertEqual(report["code_mixed_accuracy"], 1.0)
        self.assertEqual(report["ambiguous_confirmation_accuracy"], 1.0)

        for lang in CORE_20_LANGUAGES:
            self.assertIn(lang, report["per_language"])
            metrics = report["per_language"][lang]
            self.assertGreaterEqual(metrics["precision"], 0.5)
            self.assertGreaterEqual(metrics["recall"], 0.5)
            # Never claim 100% absolute certainty in calibrated probabilities
            cal_prob, is_cal = calibrator.calibrate(0.99, lang)
            self.assertTrue(is_cal)
            self.assertLess(cal_prob, 0.98)

    def test_02_unfitted_calibrator_never_claims_calibrated(self):
        unfitted = EmpiricalConfidenceCalibrator()
        engine = UniversalLanguageEngine(calibrator=unfitted)
        res = engine.detect("Hello, please check system status.")
        self.assertFalse(res.is_calibrated)

        # Fitted calibrator marks output as empirically calibrated
        _, fitted = evaluate_and_calibrate()
        cal_engine = UniversalLanguageEngine(calibrator=fitted)
        cal_res = cal_engine.detect("Hello, please check system status.")
        self.assertTrue(cal_res.is_calibrated)

    def test_03_shared_script_disambiguation(self):
        _, fitted = evaluate_and_calibrate()
        engine = UniversalLanguageEngine(calibrator=fitted)

        # Devanagari: Marathi vs Hindi vs Nepali vs Konkani
        self.assertEqual(engine.detect("मला आज माझ्या कामाची माहिती हवी आहे.").primary_language, "mr")
        self.assertEqual(engine.detect("मुझे आज अपने काम की जानकारी चाहिए।").primary_language, "hi")
        self.assertEqual(engine.detect("मलाई आज मेरो कामको जानकारी चाहिन्छ।").primary_language, "ne")
        self.assertEqual(engine.detect("म्हाका आयज म्हज्या कामाची माहिती जाय.").primary_language, "kok")

        # Arabic script: Urdu vs Arabic
        self.assertEqual(engine.detect("مجھے آج معلومات اور مدد چاہیے۔").primary_language, "ur")
        self.assertEqual(engine.detect("أحتاج إلى المساعدة والمعلومات اليوم.").primary_language, "ar")

        # Latin script: English vs Spanish vs French
        self.assertEqual(engine.detect("Hello, please check my status today.").primary_language, "en")
        self.assertEqual(engine.detect("Hola, necesito ayuda con el idioma hoy.").primary_language, "es")
        self.assertEqual(engine.detect("Bonjour, merci pour votre aide aujourd'hui.").primary_language, "fr")

    def test_04_short_numeric_and_emoji_inputs_request_confirmation(self):
        _, fitted = evaluate_and_calibrate()
        engine = UniversalLanguageEngine(calibrator=fitted)

        for edge_input in ["12345", "99.95", "😊🚀🔥", "???", "ok", "कखग", ""]:
            with self.subTest(edge_input=edge_input):
                res = engine.detect(edge_input)
                self.assertEqual(res.mode, DetectionMode.NEEDS_CONFIRMATION)
                self.assertTrue(res.requires_user_confirmation)
                self.assertIsNotNone(res.confirmation_prompt)

                ctx = build_brain_language_context(res)
                self.assertTrue(ctx.requires_user_confirmation)
                self.assertIn("Do not guess blindly", ctx.system_directive)

    def test_05_code_mixed_sentences_detected_accurately(self):
        _, fitted = evaluate_and_calibrate()
        engine = UniversalLanguageEngine(calibrator=fitted)

        res = engine.detect("Hello team, मला आज Tazvera Chain चा status तपासायचा आहे.")
        self.assertTrue(res.is_code_mixed)
        self.assertEqual(res.mode, DetectionMode.CODE_MIXED)
        self.assertIn("mr", {res.primary_language, *res.secondary_languages})
        self.assertIn("en", {res.primary_language, *res.secondary_languages})

    def test_06_privacy_guard_blocks_secrets_in_eval_cases(self):
        bad_case = LanguageEvalCase(
            case_id="leak-test",
            expected_language="en",
            text="My key is 0x4c0883a69102937d6231471b5dbb6204fe5129617082792ae468d01a3f362318",
        )
        with self.assertRaises(ValueError):
            bad_case.validate_privacy()

    def test_07_offline_isolation_no_network_or_cloud_ai_imports(self):
        pkg_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "language_engine")
        forbidden = {"urllib", "requests", "httpx", "aiohttp", "openai", "google.genai", "anthropic"}
        for fname in os.listdir(pkg_dir):
            if fname.endswith(".py"):
                with open(os.path.join(pkg_dir, fname), "r", encoding="utf-8") as f:
                    tree = ast.parse(f.read(), filename=fname)
                for node in ast.walk(tree):
                    if isinstance(node, ast.Import):
                        for alias in node.names:
                            self.assertNotIn(alias.name, forbidden)
                    elif isinstance(node, ast.ImportFrom) and node.module:
                        self.assertNotIn(node.module, forbidden)


if __name__ == "__main__":
    unittest.main(verbosity=2)
