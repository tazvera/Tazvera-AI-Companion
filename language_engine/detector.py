"""
Tazvera Universal Language Engine (`language_engine/detector.py`).

Capabilities:
1. Deterministic Unicode Script Segmentation (handles multi-script & code-mixed sentences).
2. High-precision identification for Marathi, Hindi, English, major Indian languages,
   low-resource languages (Konkani, Nepali, Swahili, etc.), and global languages.
3. Explicit calibrated confidence scores (0.0 to 1.0).
4. User Confirmation prompt when confidence is below threshold instead of blind guessing.
5. Future-ready VoiceLanguageHook fusion for local STT integration.
"""

from __future__ import annotations

import re
from typing import Dict, List, Optional, Tuple

from language_engine.models import (
    DetectionMode,
    LanguageCandidate,
    LanguageDetectionResult,
    ScriptSpan,
    VoiceLanguageHook,
)
from language_engine.profiles import (
    ARABIC_LEXICON,
    CYRILLIC_LEXICON,
    DEVANAGARI_LEXICON,
    LANGUAGE_DISPLAY_NAMES,
    LATIN_LEXICON,
    UNICODE_SCRIPT_RANGES,
    UNIQUE_SCRIPT_DEFAULT_LANG,
)


def classify_char_script(ch: str) -> Optional[str]:
    code = ord(ch)
    for script_name, start, end in UNICODE_SCRIPT_RANGES:
        if start <= code <= end:
            return script_name
    return None


def segment_by_script(text: str) -> List[Tuple[str, str]]:
    """Splits text into contiguous script segments while preserving neutral punctuation/spaces."""
    segments: List[Tuple[str, str]] = []
    current_script: Optional[str] = None
    buffer: List[str] = []

    for ch in text:
        sc = classify_char_script(ch)
        if sc is None:
            if buffer:
                buffer.append(ch)
            continue

        if current_script is None:
            current_script = sc
            buffer.append(ch)
        elif sc == current_script:
            buffer.append(ch)
        else:
            seg_text = "".join(buffer).strip()
            if seg_text:
                segments.append((current_script, seg_text))
            current_script = sc
            buffer = [ch]

    if current_script is not None and buffer:
        seg_text = "".join(buffer).strip()
        if seg_text:
            segments.append((current_script, seg_text))

    return segments


class UniversalLanguageEngine:
    """
    Offline, deterministic + lexical/script-scoring Universal Language Engine.
    Maintains backward compatibility with English (Primary), Hindi (Secondary), Marathi (Tertiary).
    """

    def __init__(self, confirmation_threshold: float = 0.65) -> None:
        if not 0.1 <= confirmation_threshold <= 0.95:
            raise ValueError("confirmation_threshold must be between 0.1 and 0.95.")
        self.confirmation_threshold = confirmation_threshold

    def _score_devanagari(self, text: str) -> List[LanguageCandidate]:
        tokens = re.findall(r"[\u0900-\u097F]+", text)
        scores: Dict[str, float] = {lang: 0.0 for lang in DEVANAGARI_LEXICON}

        for tok in tokens:
            for lang, vocab in DEVANAGARI_LEXICON.items():
                if tok in vocab:
                    scores[lang] += 2.0

        # Distinctive orthographic markers
        if "ळ" in text:
            scores["mr"] += 3.0
        if any(w in text for w in ("आहे", "नाही", "म्हणजे", "माझं", "तुझं")):
            scores["mr"] += 2.5
        if any(w in text for w in ("है", "हैं", "नहीं", "क्योंकि", "मुझे")):
            scores["hi"] += 2.5
        if any(w in text for w in ("छ", "छन्", "गर्नुहोस्", "तपाईं")):
            scores["ne"] += 2.5
        if any(w in text for w in ("आसा", "कितें", "म्हाका", "तुका")):
            scores["kok"] += 2.5

        total_hits = sum(scores.values())
        ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)

        candidates: List[LanguageCandidate] = []
        if total_hits == 0:
            # Ambiguous Devanagari without lexical hits -> low confidence, triggers confirmation
            candidates.append(LanguageCandidate(language="hi", script="Devanagari", confidence=0.45))
            candidates.append(LanguageCandidate(language="mr", script="Devanagari", confidence=0.42))
            return candidates

        top_score = ranked[0][1]
        second_score = ranked[1][1] if len(ranked) > 1 else 0.0
        margin = (top_score - second_score) / max(top_score, 1.0)

        for idx, (lang, sc) in enumerate(ranked):
            if sc <= 0:
                continue
            if idx == 0:
                conf = min(0.98, 0.62 + 0.25 * margin + min(0.11, top_score * 0.02))
            else:
                conf = max(0.10, (sc / max(total_hits, 1.0)) * 0.65)
            candidates.append(LanguageCandidate(language=lang, script="Devanagari", confidence=conf))

        return candidates

    def _score_shared_lexicon(
        self,
        text: str,
        script_name: str,
        lexicon: Dict[str, frozenset[str]],
        token_pattern: str,
        default_lang: str,
    ) -> List[LanguageCandidate]:
        tokens = [t.lower() for t in re.findall(token_pattern, text)]
        scores: Dict[str, float] = {lang: 0.0 for lang in lexicon}

        for tok in tokens:
            for lang, vocab in lexicon.items():
                if tok in vocab:
                    scores[lang] += 2.0

        # Script-specific character hints for Urdu vs Arabic
        if script_name == "Arabic":
            if any(ch in text for ch in ("ٹ", "ڈ", "ڑ", "ے", "ں", "ہ")):
                scores["ur"] += 3.5

        total_hits = sum(scores.values())
        if total_hits == 0:
            return [LanguageCandidate(language=default_lang, script=script_name, confidence=0.48)]

        ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        top_score = ranked[0][1]
        second_score = ranked[1][1] if len(ranked) > 1 else 0.0
        margin = (top_score - second_score) / max(top_score, 1.0)

        results: List[LanguageCandidate] = []
        for idx, (lang, sc) in enumerate(ranked):
            if sc <= 0:
                continue
            if idx == 0:
                conf = min(0.98, 0.64 + 0.24 * margin + min(0.10, top_score * 0.02))
            else:
                conf = max(0.10, (sc / max(total_hits, 1.0)) * 0.60)
            results.append(LanguageCandidate(language=lang, script=script_name, confidence=conf))
        return results

    def _detect_segment(self, script_name: str, seg_text: str) -> List[LanguageCandidate]:
        if script_name in UNIQUE_SCRIPT_DEFAULT_LANG:
            lang = UNIQUE_SCRIPT_DEFAULT_LANG[script_name]
            conf = 0.94 if len(seg_text) >= 2 else 0.72
            return [LanguageCandidate(language=lang, script=script_name, confidence=conf)]

        if script_name == "Devanagari":
            return self._score_devanagari(seg_text)
        if script_name == "Latin":
            return self._score_shared_lexicon(
                seg_text, "Latin", LATIN_LEXICON, r"[A-Za-zÀ-ÿ]+", default_lang="en"
            )
        if script_name == "Arabic":
            return self._score_shared_lexicon(
                seg_text, "Arabic", ARABIC_LEXICON, r"[؀-ۿ]+", default_lang="ar"
            )
        if script_name == "Cyrillic":
            return self._score_shared_lexicon(
                seg_text, "Cyrillic", CYRILLIC_LEXICON, r"[Ѐ-ӿ]+", default_lang="ru"
            )

        return [LanguageCandidate(language="en", script=script_name, confidence=0.40)]

    def _build_confirmation_prompt(self, candidates: List[LanguageCandidate]) -> str:
        top_names = [
            LANGUAGE_DISPLAY_NAMES.get(c.language, c.language)
            for c in candidates[:3]
        ]
        options_str = " / ".join(top_names) if top_names else "English / हिंदी / मराठी"
        return (
            f"Language is uncertain. Please confirm your preferred language ({options_str}) / "
            f"कृपया अपनी भाषा की पुष्टि करें ({options_str}) / "
            f"कृपया तुमची भाषा निश्चित करा ({options_str})."
        )

    def detect(
        self,
        text: str,
        preferred_language: Optional[str] = None,
        voice_hook: Optional[VoiceLanguageHook] = None,
    ) -> LanguageDetectionResult:
        clean_text = (text or "").strip()
        pref = (preferred_language or "").strip().lower()

        # 1. Explicit user language choice always wins (unless 'auto')
        if pref and pref != "auto":
            return LanguageDetectionResult(
                primary_language=pref,
                confidence=1.0,
                mode=DetectionMode.EXPLICIT_USER,
                requires_user_confirmation=False,
                confirmation_prompt=None,
                candidates=[LanguageCandidate(language=pref, script="Explicit", confidence=1.0)],
            )

        # 2. Empty or punctuation-only input -> low confidence, ask confirmation
        raw_segments = segment_by_script(clean_text)
        if not raw_segments:
            default_candidates = [
                LanguageCandidate(language="en", script="None", confidence=0.33),
                LanguageCandidate(language="hi", script="None", confidence=0.33),
                LanguageCandidate(language="mr", script="None", confidence=0.33),
            ]
            return LanguageDetectionResult(
                primary_language="en",
                confidence=0.33,
                mode=DetectionMode.NEEDS_CONFIRMATION,
                requires_user_confirmation=True,
                confirmation_prompt=self._build_confirmation_prompt(default_candidates),
                candidates=default_candidates,
            )

        # 3. Analyze each script span independently (handles code-mixing across scripts)
        spans: List[ScriptSpan] = []
        lang_weights: Dict[str, float] = {}
        all_candidates: List[LanguageCandidate] = []
        total_chars = sum(len(seg) for _, seg in raw_segments)

        for script_name, seg_text in raw_segments:
            seg_candidates = self._detect_segment(script_name, seg_text)
            top = seg_candidates[0]
            weight = (len(seg_text) / max(total_chars, 1)) * top.confidence
            lang_weights[top.language] = lang_weights.get(top.language, 0.0) + weight

            spans.append(
                ScriptSpan(
                    script=script_name,
                    text=seg_text,
                    char_count=len(seg_text),
                    inferred_language=top.language,
                    confidence=top.confidence,
                )
            )
            all_candidates.extend(seg_candidates)

        # 4. Fuse optional local Voice STT language hint if provided
        if voice_hook and voice_hook.acoustic_language_hint and voice_hook.acoustic_confidence > 0:
            hint_lang = voice_hook.acoustic_language_hint.strip().lower()
            acoustic_conf = min(1.0, voice_hook.acoustic_confidence)
            lang_weights[hint_lang] = lang_weights.get(hint_lang, 0.0) + (0.60 * acoustic_conf)
            spans.append(
                ScriptSpan(
                    script="AcousticSTT",
                    text=voice_hook.transcript or clean_text,
                    char_count=len(voice_hook.transcript or clean_text),
                    inferred_language=hint_lang,
                    confidence=acoustic_conf,
                )
            )
            all_candidates.append(
                LanguageCandidate(
                    language=hint_lang,
                    script="AcousticSTT",
                    confidence=acoustic_conf,
                )
            )

        # Aggregate & rank languages
        ranked_langs = sorted(lang_weights.items(), key=lambda x: x[1], reverse=True)
        primary_lang = ranked_langs[0][0]
        secondary_langs = [lang for lang, _ in ranked_langs[1:] if lang != primary_lang]

        # Primary confidence comes from highest-weighted span confidence
        matching_span_confs = [s.confidence for s in spans if s.inferred_language == primary_lang]
        primary_conf = max(matching_span_confs) if matching_span_confs else min(0.95, ranked_langs[0][1])

        # Deduplicate candidate list preserving highest confidence per language
        best_by_lang: Dict[str, LanguageCandidate] = {}
        for cand in all_candidates:
            existing = best_by_lang.get(cand.language)
            if existing is None or cand.confidence > existing.confidence:
                best_by_lang[cand.language] = cand
        dedup_candidates = sorted(best_by_lang.values(), key=lambda c: c.confidence, reverse=True)

        is_code_mixed = len(secondary_langs) > 0
        needs_confirm = primary_conf < self.confirmation_threshold

        if needs_confirm:
            mode = DetectionMode.NEEDS_CONFIRMATION
            confirm_prompt = self._build_confirmation_prompt(dedup_candidates)
        elif is_code_mixed:
            mode = DetectionMode.CODE_MIXED
            confirm_prompt = None
        else:
            mode = DetectionMode.SINGLE_LANGUAGE
            confirm_prompt = None

        return LanguageDetectionResult(
            primary_language=primary_lang,
            confidence=primary_conf,
            mode=mode,
            requires_user_confirmation=needs_confirm,
            confirmation_prompt=confirm_prompt,
            secondary_languages=secondary_langs,
            candidates=dedup_candidates,
            script_spans=spans,
            is_code_mixed=is_code_mixed,
        )


def detect_universal_language(
    text: str,
    preferred_language: Optional[str] = None,
    voice_hook: Optional[VoiceLanguageHook] = None,
) -> LanguageDetectionResult:
    return UniversalLanguageEngine().detect(
        text=text,
        preferred_language=preferred_language,
        voice_hook=voice_hook,
    )
