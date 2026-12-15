"""
AI Brain Language Bridge (`language_engine/brain_bridge.py`).

Connects UniversalLanguageEngine outputs cleanly to any local AI Brain (`LocalOllamaProvider`
or future `tazvera-slm`) without modifying files currently under review in PR #16.
Enforces zero wallet/consensus control and preserves user consent.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Optional

from language_engine.models import LanguageDetectionResult
from language_engine.profiles import LANGUAGE_DISPLAY_NAMES


LANGUAGE_RESPONSE_RULES: Dict[str, str] = {
    "en": "Respond in clear, natural, and respectful English.",
    "hi": "कृपया स्वाभाविक, स्पष्ट और सम्मानजनक हिंदी (देवनागरी लिपि) में उत्तर दें।",
    "mr": "कृपया नैसर्गिक, स्पष्ट आणि आदरपूर्वक मराठीत (मराठी लिपीत) उत्तर द्या।",
}


@dataclass(frozen=True)
class UniversalBrainContext:
    target_language: str
    language_name: str
    confidence: float
    is_code_mixed: bool
    secondary_languages: list[str]
    requires_user_confirmation: bool
    confirmation_prompt: Optional[str]
    system_directive: str


def build_brain_language_context(detection: LanguageDetectionResult) -> UniversalBrainContext:
    lang = detection.primary_language
    display_name = LANGUAGE_DISPLAY_NAMES.get(lang, lang)

    if detection.requires_user_confirmation:
        directive = (
            "Language detection confidence is low. Do not guess blindly; ask the user to confirm "
            "their preferred language before proceeding."
        )
    elif lang in LANGUAGE_RESPONSE_RULES:
        directive = LANGUAGE_RESPONSE_RULES[lang]
    else:
        directive = (
            f"Respond naturally and respectfully in {display_name} (ISO code: {lang}). "
            "Preserve technical terms accurately."
        )

    if detection.is_code_mixed and detection.secondary_languages and not detection.requires_user_confirmation:
        sec_names = ", ".join(
            LANGUAGE_DISPLAY_NAMES.get(s, s) for s in detection.secondary_languages
        )
        directive += (
            f" Note: The user's message mixes {display_name} with {sec_names}; "
            f"understand both seamlessly while replying primarily in {display_name}."
        )

    return UniversalBrainContext(
        target_language=lang,
        language_name=display_name,
        confidence=detection.confidence,
        is_code_mixed=detection.is_code_mixed,
        secondary_languages=list(detection.secondary_languages),
        requires_user_confirmation=detection.requires_user_confirmation,
        confirmation_prompt=detection.confirmation_prompt,
        system_directive=directive,
    )
