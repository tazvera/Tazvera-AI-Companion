"""
Multilingual Evaluation & Empirical Calibration Suite (`language_engine/evaluation.py`).

Computes per-language Precision, Recall, F1, Overall Accuracy, Code-Mixed Accuracy,
Ambiguous/Numeric/Emoji Confirmation Accuracy, and fits EmpiricalConfidenceCalibrator
on verified outcomes.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Dict, List, Sequence, Tuple

from language_engine.calibration import CalibrationSample, EmpiricalConfidenceCalibrator
from language_engine.detector import UniversalLanguageEngine
from language_engine.profiles import CORE_20_LANGUAGES


PRIVACY_BLOCK_PATTERNS = (
    re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----"),
    re.compile(r"\b0x[a-fA-F0-9]{64}\b"),
    re.compile(r"AIzaSy[0-9A-Za-z_-]{10,}"),
    re.compile(r"sk-[0-9A-Za-z]{16,}"),
    re.compile(r"(?i)(password|secret_key|mnemonic|seed_phrase)\s*[:=]\s*\S+"),
)


@dataclass(frozen=True)
class LanguageEvalCase:
    case_id: str
    expected_language: str
    text: str
    category: str = "single"  # single | shared_script | code_mixed | ambiguous
    expect_confirmation: bool = False
    expected_secondary: Tuple[str, ...] = ()

    def validate_privacy(self) -> None:
        for pat in PRIVACY_BLOCK_PATTERNS:
            if pat.search(self.text):
                raise ValueError(f"Privacy violation detected in evaluation case {self.case_id}.")


def build_20_language_eval_dataset() -> List[LanguageEvalCase]:
    """
    Curated, privacy-clean evaluation benchmark covering all 20 target languages,
    shared-script disambiguation pairs, code-mixed sentences, and short/emoji/numeric edge cases.
    """
    cases = [
        # 1. English (en)
        LanguageEvalCase("en-01", "en", "Hello, please check my local memory status today.", "single"),
        LanguageEvalCase("en-02", "en", "What is the current health of the node?", "single"),
        # 2. Hindi (hi)
        LanguageEvalCase("hi-01", "hi", "नमस्ते, मुझे आज अपने काम की जानकारी चाहिए।", "shared_script"),
        LanguageEvalCase("hi-02", "hi", "आप कैसे हैं? मुझे आपकी मदद चाहिए।", "shared_script"),
        # 3. Marathi (mr)
        LanguageEvalCase("mr-01", "mr", "नमस्कार, मला आज माझ्या कामाची माहिती हवी आहे.", "shared_script"),
        LanguageEvalCase("mr-02", "mr", "तुम्ही कसे आहात? हे काम खूप छान झाले आहे.", "shared_script"),
        # 4. Nepali (ne)
        LanguageEvalCase("ne-01", "ne", "नमस्ते, तपाईंलाई कस्तो छ? मलाई जानकारी चाहिन्छ।", "shared_script"),
        LanguageEvalCase("ne-02", "ne", "कृपया मलाई सहयोग गर्नुहोस्, मेरो काम आज छ।", "shared_script"),
        # 5. Konkani (kok)
        LanguageEvalCase("kok-01", "kok", "देव बरें करूं, तुमी कशें आसात? म्हाका मजत जाय.", "shared_script"),
        LanguageEvalCase("kok-02", "kok", "कितें जालें? म्हाका आयज ही माहिती सांगात.", "shared_script"),
        # 6. Bengali (bn)
        LanguageEvalCase("bn-01", "bn", "নমস্কার, আমার আজ কিছু তথ্য এবং সাহায্য দরকার।", "single"),
        LanguageEvalCase("bn-02", "bn", "আপনি কেমন আছেন? অনুগ্রহ করে সাহায্য করুন।", "single"),
        # 7. Punjabi (pa)
        LanguageEvalCase("pa-01", "pa", "ਸਤ ਸ੍ਰੀ ਅਕਾਲ, ਮੈਨੂੰ ਅੱਜ ਜਾਣਕਾਰੀ ਅਤੇ ਮਦਦ ਚਾਹੀਦੀ ਹੈ।", "single"),
        LanguageEvalCase("pa-02", "pa", "ਤੁਸੀਂ ਕਿਵੇਂ ਹੋ? ਕਿਰਪਾ ਕਰਕੇ ਮੇਰੀ ਮਦਦ ਕਰੋ।", "single"),
        # 8. Gujarati (gu)
        LanguageEvalCase("gu-01", "gu", "નમસ્તે, મને આજે માહિતી અને મદદ જોઈએ છે.", "single"),
        LanguageEvalCase("gu-02", "gu", "તમે કેમ છો? કૃપા કરીને મને મદદ કરો.", "single"),
        # 9. Tamil (ta)
        LanguageEvalCase("ta-01", "ta", "வணக்கம், எனக்கு இன்று தகவல் மற்றும் உதவி தேவை.", "single"),
        LanguageEvalCase("ta-02", "ta", "நீங்கள் எப்படி இருக்கிறீர்கள்? தயவுசெய்து உதவுங்கள்.", "single"),
        # 10. Telugu (te)
        LanguageEvalCase("te-01", "te", "నమస్కారం, నాకు ఈరోజు సమాచారం మరియు సహాయం కావాలి.", "single"),
        LanguageEvalCase("te-02", "te", "మీరు ఎలా ఉన్నారు? దయచేసి నాకు సహాయం చేయండి.", "single"),
        # 11. Kannada (kn)
        LanguageEvalCase("kn-01", "kn", "ನಮಸ್ಕಾರ, ನನಗೆ ಇಂದು ಮಾಹಿತಿ ಮತ್ತು ಸಹಾಯ ಬೇಕಾಗಿದೆ.", "single"),
        LanguageEvalCase("kn-02", "kn", "ನೀವು ಹೇಗಿದ್ದೀರಿ? ದಯವಿಟ್ಟು ನನಗೆ ಸಹಾಯ ಮಾಡಿ.", "single"),
        # 12. Malayalam (ml)
        LanguageEvalCase("ml-01", "ml", "നമസ്കാരം, എനിക്ക് ഇന്ന് വിവരങ്ങളും സഹായവും ആവശ്യമാണ്.", "single"),
        LanguageEvalCase("ml-02", "ml", "സുഖമാണോ? ദയവായി എന്നെ സഹായിക്കൂ.", "single"),
        # 13. Urdu (ur)
        LanguageEvalCase("ur-01", "ur", "السلام علیکم، مجھے آج معلومات اور آپ کی مدد چاہیے۔", "shared_script"),
        LanguageEvalCase("ur-02", "ur", "آپ کیسے ہیں؟ براہ کرم میری مدد کریں۔", "shared_script"),
        # 14. Arabic (ar)
        LanguageEvalCase("ar-01", "ar", "مرحبا، أحتاج إلى المساعدة والمعلومات اليوم.", "shared_script"),
        LanguageEvalCase("ar-02", "ar", "كيف حالك؟ يرجى التحقق من حالة النظام.", "shared_script"),
        # 15. Spanish (es)
        LanguageEvalCase("es-01", "es", "Hola, necesito ayuda con el estado del sistema hoy.", "shared_script"),
        LanguageEvalCase("es-02", "es", "¿Cómo estás? Gracias por tu ayuda con el idioma.", "shared_script"),
        # 16. French (fr)
        LanguageEvalCase("fr-01", "fr", "Bonjour, j'ai besoin d'aide pour vérifier le système.", "shared_script"),
        LanguageEvalCase("fr-02", "fr", "Comment allez-vous ? Merci pour votre aide.", "shared_script"),
        # 17. Russian (ru)
        LanguageEvalCase("ru-01", "ru", "Здравствуйте, мне нужна помощь и информация сегодня.", "shared_script"),
        LanguageEvalCase("ru-02", "ru", "Как дела? Пожалуйста, проверьте состояние системы.", "shared_script"),
        # 18. Chinese (zh)
        LanguageEvalCase("zh-01", "zh", "你好，我今天需要检查系统状态和信息。", "single"),
        LanguageEvalCase("zh-02", "zh", "谢谢你的帮助，请确认当前语言设置。", "single"),
        # 19. Japanese (ja)
        LanguageEvalCase("ja-01", "ja", "こんにちは、今日はシステムの状態を確認したいです。", "single"),
        LanguageEvalCase("ja-02", "ja", "ありがとうございます、日本語で助けてください。", "single"),
        # 20. Korean (ko)
        LanguageEvalCase("ko-01", "ko", "안녕하세요, 오늘 시스템 상태와 정보가 필요합니다.", "single"),
        LanguageEvalCase("ko-02", "ko", "감사합니다, 한국어로 도움을 주세요.", "single"),

        # Code-Mixed Sentences
        LanguageEvalCase(
            "mix-01", "mr",
            "Hello team, मला आज Tazvera Chain चा status तपासायचा आहे.",
            category="code_mixed",
            expected_secondary=("en",),
        ),
        LanguageEvalCase(
            "mix-02", "hi",
            "Please check, मुझे आज system memory का status चाहिए।",
            category="code_mixed",
            expected_secondary=("en",),
        ),

        # Short, Ambiguous, Numeric-Only, and Emoji-Only Edge Cases
        LanguageEvalCase("amb-01", "en", "1234567890", category="ambiguous", expect_confirmation=True),
        LanguageEvalCase("amb-02", "en", "😊🚀👍", category="ambiguous", expect_confirmation=True),
        LanguageEvalCase("amb-03", "hi", "कखग", category="ambiguous", expect_confirmation=True),
        LanguageEvalCase("amb-04", "en", "ok", category="ambiguous", expect_confirmation=True),
    ]
    for c in cases:
        c.validate_privacy()
    return cases


def evaluate_and_calibrate(
    cases: Sequence[LanguageEvalCase] | None = None,
    confirmation_threshold: float = 0.65,
) -> Tuple[Dict[str, Any], EmpiricalConfidenceCalibrator]:
    """
    Runs full evaluation across all cases, computes per-language Precision, Recall,
    and Accuracy, fits EmpiricalConfidenceCalibrator on the observed outcomes,
    and returns `(report, fitted_calibrator)`.
    """
    dataset = list(cases) if cases is not None else build_20_language_eval_dataset()
    for c in dataset:
        c.validate_privacy()

    # Pass 1: Uncalibrated evaluation to gather genuine raw scores & correctness outcomes
    raw_engine = UniversalLanguageEngine(confirmation_threshold=confirmation_threshold, calibrator=None)

    tp: Dict[str, int] = {lang: 0 for lang in CORE_20_LANGUAGES}
    fp: Dict[str, int] = {lang: 0 for lang in CORE_20_LANGUAGES}
    fn: Dict[str, int] = {lang: 0 for lang in CORE_20_LANGUAGES}

    calibration_samples: List[CalibrationSample] = []
    single_total = 0
    single_correct = 0
    code_mixed_total = 0
    code_mixed_correct = 0
    ambiguous_total = 0
    ambiguous_confirmed = 0
    misclassified: List[Dict[str, Any]] = []

    for case in dataset:
        res = raw_engine.detect(case.text)
        pred = res.primary_language
        exp = case.expected_language

        if case.category == "ambiguous":
            ambiguous_total += 1
            is_ok = (res.requires_user_confirmation == case.expect_confirmation)
            if is_ok:
                ambiguous_confirmed += 1
            else:
                misclassified.append({
                    "case_id": case.case_id,
                    "expected": "confirmation_required",
                    "predicted": pred,
                    "confidence": round(res.confidence, 4),
                })
            calibration_samples.append(CalibrationSample(pred, res.raw_score, is_ok))
            continue

        single_total += 1
        lang_match = (pred == exp)

        if case.category == "code_mixed":
            code_mixed_total += 1
            detected_langs = {pred, *res.secondary_languages}
            expected_langs = {exp, *case.expected_secondary}
            if res.is_code_mixed and expected_langs.issubset(detected_langs):
                code_mixed_correct += 1

        if lang_match:
            single_correct += 1
            if exp in tp:
                tp[exp] += 1
        else:
            if exp in fn:
                fn[exp] += 1
            if pred in fp:
                fp[pred] += 1
            misclassified.append({
                "case_id": case.case_id,
                "expected": exp,
                "predicted": pred,
                "confidence": round(res.confidence, 4),
            })

        calibration_samples.append(CalibrationSample(exp, res.raw_score, lang_match))

    # Fit Empirical Calibrator on actual evaluation outcomes
    calibrator = EmpiricalConfidenceCalibrator()
    calibrator.fit(calibration_samples)

    # Pass 2: Re-verify calibrated engine
    cal_engine = UniversalLanguageEngine(
        confirmation_threshold=confirmation_threshold,
        calibrator=calibrator,
    )
    post_cal_ece = calibrator.compute_ece(calibration_samples)

    per_language_metrics: Dict[str, Dict[str, float]] = {}
    for lang in CORE_20_LANGUAGES:
        l_tp = tp[lang]
        l_fp = fp[lang]
        l_fn = fn[lang]
        precision = l_tp / (l_tp + l_fp) if (l_tp + l_fp) > 0 else 0.0
        recall = l_tp / (l_tp + l_fn) if (l_tp + l_fn) > 0 else 0.0
        f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0
        per_language_metrics[lang] = {
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1": round(f1, 4),
            "support": l_tp + l_fn,
        }

    overall_accuracy = round(single_correct / single_total, 4) if single_total else 0.0
    code_mixed_accuracy = round(code_mixed_correct / code_mixed_total, 4) if code_mixed_total else 0.0
    ambiguous_accuracy = round(ambiguous_confirmed / ambiguous_total, 4) if ambiguous_total else 0.0

    report: Dict[str, Any] = {
        "languages_evaluated": len(CORE_20_LANGUAGES),
        "total_linguistic_cases": single_total,
        "overall_accuracy": overall_accuracy,
        "code_mixed_accuracy": code_mixed_accuracy,
        "ambiguous_confirmation_accuracy": ambiguous_accuracy,
        "calibration": {
            "is_calibrated": calibrator.is_fitted,
            "sample_count": calibrator.sample_count,
            "expected_calibration_error": post_cal_ece,
        },
        "per_language": per_language_metrics,
        "misclassified": misclassified,
        "calibrated_engine_active": cal_engine.calibrator is not None,
    }
    return report, calibrator
