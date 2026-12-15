"""
Comprehensive Automated Tests for Tazvera Universal Language Engine — Phase 1.
Covers:
- Marathi, Hindi, English backward compatibility & disambiguation
- Indian regional & low-resource languages (Gujarati, Tamil, Bengali, Punjabi, Konkani, Nepali, Urdu, Swahili)
- Global languages & scripts (Spanish, French, German, Arabic, Russian, Japanese, Korean, Chinese)
- Multi-language / Code-Mixed single sentences (e.g., English + Marathi, English + Hindi)
- Confidence scores & User Confirmation trigger when confidence is low
- Explicit user language preference override
- AI Brain Bridge directive generation
- Future VoiceLanguageHook integration
- Offline/Zero-external-API security guarantee
"""

from __future__ import annotations

import ast
import os
import unittest

from language_engine import (
    DetectionMode,
    UniversalLanguageEngine,
    VoiceLanguageHook,
    build_brain_language_context,
    detect_universal_language,
)


class TestUniversalLanguageEnginePhase1(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = UniversalLanguageEngine(confirmation_threshold=0.65)

    def test_01_core_marathi_hindi_english_preserved(self):
        res_en = self.engine.detect("Hello, please check my system memory status.")
        self.assertEqual(res_en.primary_language, "en")
        self.assertGreaterEqual(res_en.confidence, 0.75)
        self.assertFalse(res_en.requires_user_confirmation)

        res_hi = self.engine.detect("नमस्ते, मुझे आज अपने काम की जानकारी चाहिए।")
        self.assertEqual(res_hi.primary_language, "hi")
        self.assertGreaterEqual(res_hi.confidence, 0.75)
        self.assertFalse(res_hi.requires_user_confirmation)

        res_mr = self.engine.detect("नमस्कार, मला आज माझ्या कामाची माहिती हवी आहे.")
        self.assertEqual(res_mr.primary_language, "mr")
        self.assertGreaterEqual(res_mr.confidence, 0.75)
        self.assertFalse(res_mr.requires_user_confirmation)

    def test_02_indian_and_low_resource_languages(self):
        cases = [
            ("કેમ છો? મને માહિતી જોઈએ છે.", "gu"),
            ("வணக்கம், எனக்கு உதவி தேவை.", "ta"),
            ("নমস্কার, আমার সাহায্য দরকার।", "bn"),
            ("ਸਤ ਸ੍ਰੀ ਅਕਾਲ, ਮੈਨੂੰ ਮਦਦ ਚਾਹੀਦੀ ਹੈ।", "pa"),
            ("तुमी कशें आसात? म्हाका मदत जाय.", "kok"),
            ("तपाईंलाई कस्तो छ? मलाई जानकारी चाहिन्छ।", "ne"),
            ("السلام علیکم، مجھے آپ کی مدد چاہیے۔", "ur"),
            ("Habari yako, tafadhali nisaidie.", "sw"),
        ]
        for text, expected_lang in cases:
            with self.subTest(expected_lang=expected_lang):
                res = self.engine.detect(text)
                self.assertEqual(res.primary_language, expected_lang)
                self.assertGreaterEqual(res.confidence, 0.65)

    def test_03_global_languages_and_scripts(self):
        cases = [
            ("Hola, gracias por tu ayuda con el idioma.", "es"),
            ("Bonjour, merci pour votre aide avec la langue.", "fr"),
            ("Hallo, danke für Ihre Hilfe mit der Sprache.", "de"),
            ("مرحبا، شكرا على المساعدة في اللغة.", "ar"),
            ("Привет, спасибо за помощь с языком.", "ru"),
            ("こんにちは、助けてください。", "ja"),
            ("안녕하세요, 도움이 필요합니다.", "ko"),
            ("你好，请帮我检查系统状态。", "zh"),
        ]
        for text, expected_lang in cases:
            with self.subTest(expected_lang=expected_lang):
                res = self.engine.detect(text)
                self.assertEqual(res.primary_language, expected_lang)
                self.assertGreaterEqual(res.confidence, 0.65)

    def test_04_code_mixed_multi_language_sentence(self):
        mixed_text = "Hello team, मला आज Tazvera Chain चा status तपासायचा आहे."
        res = self.engine.detect(mixed_text)
        self.assertTrue(res.is_code_mixed)
        self.assertEqual(res.mode, DetectionMode.CODE_MIXED)
        detected_set = {res.primary_language, *res.secondary_languages}
        self.assertIn("en", detected_set)
        self.assertIn("mr", detected_set)
        self.assertGreaterEqual(len(res.script_spans), 2)

    def test_05_uncertain_input_triggers_user_confirmation(self):
        # Ambiguous single word without clear lexical markers
        res = self.engine.detect("कखग")
        self.assertEqual(res.mode, DetectionMode.NEEDS_CONFIRMATION)
        self.assertTrue(res.requires_user_confirmation)
        self.assertLess(res.confidence, 0.65)
        self.assertIsNotNone(res.confirmation_prompt)

        # Empty/symbols input also asks confirmation rather than guessing
        res_empty = self.engine.detect("12345 ???")
        self.assertTrue(res_empty.requires_user_confirmation)

    def test_06_explicit_user_preference_respected(self):
        res = self.engine.detect("Hello friend", preferred_language="mr")
        self.assertEqual(res.primary_language, "mr")
        # Phase 2 calibrates an explicit choice at 0.99 rather than a literal
        # 1.0, so assert what matters: high confidence and no confirmation.
        self.assertGreaterEqual(res.confidence, 0.95)
        self.assertFalse(res.requires_user_confirmation)
        self.assertEqual(res.mode, DetectionMode.EXPLICIT_USER)
        self.assertFalse(res.requires_user_confirmation)

    def test_07_brain_bridge_passes_language_context_cleanly(self):
        det = detect_universal_language("Hello, मला मदत हवी आहे.")
        ctx = build_brain_language_context(det)
        self.assertTrue(ctx.is_code_mixed)
        self.assertIn("Understand both seamlessly", ctx.system_directive.replace("understand", "Understand"))

    def test_08_voice_hook_extensibility(self):
        hook = VoiceLanguageHook(
            transcript="तपासणी",
            acoustic_language_hint="mr",
            acoustic_confidence=0.92,
        )
        res = self.engine.detect("तपासणी", voice_hook=hook)
        self.assertEqual(res.primary_language, "mr")

    def test_09_no_network_or_external_ai_imports_in_language_engine(self):
        pkg_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "language_engine")
        forbidden_modules = {"urllib", "requests", "httpx", "aiohttp", "openai", "google.genai", "anthropic"}
        for fname in os.listdir(pkg_dir):
            if fname.endswith(".py"):
                with open(os.path.join(pkg_dir, fname), "r", encoding="utf-8") as f:
                    tree = ast.parse(f.read(), filename=fname)
                for node in ast.walk(tree):
                    if isinstance(node, ast.Import):
                        for alias in node.names:
                            self.assertNotIn(alias.name, forbidden_modules)
                    elif isinstance(node, ast.ImportFrom) and node.module:
                        self.assertNotIn(node.module, forbidden_modules)


if __name__ == "__main__":
    unittest.main(verbosity=2)
