"""Structured reasoning and self-check for Tazvera AI Companion.

This is Brain component #1: break a question into steps, then check a draft
answer before it is shown as final.

Honest limits:
- No trained Tazvera reasoning model lives here.
- Planning is deterministic scaffolding (language-aware templates).
- Optional ``generate_fn`` may call the existing local provider; this module
  never opens a network connection by itself.
- Existing ``brain.py`` / ``local_provider.py`` are not rewritten.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Callable, Sequence


GenerateFn = Callable[[str, str], str | None]


@dataclass(frozen=True)
class ReasoningStep:
    index: int
    title: str
    detail: str


@dataclass(frozen=True)
class ReasoningPlan:
    question: str
    language: str
    steps: tuple[ReasoningStep, ...]


@dataclass(frozen=True)
class SelfCheckResult:
    ok: bool
    issues: tuple[str, ...]
    revised_hint: str | None = None


@dataclass(frozen=True)
class ReasoningResult:
    plan: ReasoningPlan
    draft_answer: str
    final_answer: str
    check: SelfCheckResult
    used_provider: bool


# Conservative markers: false positives only add a check issue, never execute.
# Phrases that claim provenance. Used only to catch a citation that has nothing
# behind it; the words themselves are ordinary.
_SOURCE_CLAIM = re.compile(
    r"(according to|the docs? say|documentation says|source:|as documented"
    r"|दस्तऐवजानुसार|दस्तऐवजात|स्रोत:|नोंदीनुसार"
    r"|दस्तावेज़ के अनुसार|स्रोत:)",
    re.IGNORECASE,
)

# Words that claim certainty. With no facts in front of the model, certainty is
# the one thing it cannot have.
_CERTAIN = re.compile(
    r"(definitely|certainly|for sure|guaranteed|100%"
    r"|नक्कीच|निश्चितपणे|पक्कं|खात्रीने"
    r"|निश्चित|पक्का|ज़रूर)",
    re.IGNORECASE,
)

# Claims to sense a feeling, a thought or a body. The app has no such sense; an
# answer that says otherwise is inventing a capability.
_MIND_READING = re.compile(
    r"(i can (see|tell|sense) (that )?you('| a)re (sad|angry|upset|happy)"
    r"|i know what you('| a)re thinking"
    r"|your heart ?beat|i can read your (feelings|thoughts|mind)"
    r"|मला जाणवतंय तू|तुझ्या मनात काय आहे ते मला माहीत"
    r"|तुम्हारी धड़कन|मैं तुम्हारे मन की बात जानता"
    r"|तुम दुखी हो यह मुझे पता है)",
    re.IGNORECASE,
)

_ACTION_CLAIM = re.compile(
    r"("
    r"\bi have (transferred|sent|deleted|executed|approved)\b|"
    r"\b(funds?|money|crypto)\s+(have\s+been|were)\s+(sent|transferred)\b|"
    r"\btransfer(?:red)?\s+(?:is|was)\s+complete\b|"
    # Marathi and Hindi put words between the doer and the deed, so the gap is
    # allowed here: "मी तुमचे 100 TZV पाठवले आहेत" is still a claim.
    r"मी[^.|]{0,40}(पाठवल|ट्रान्सफर\s*केल|पूर्ण\s*केल|काढून\s*टाकल)|"
    r"मैंने[^.|]{0,40}(भेज\s*दिया|ट्रांसफर\s*कर\s*दिया|मिटा\s*दिया|हटा\s*दिया)"
    r")",
    re.IGNORECASE,
)

_WORD = re.compile(r"[^\W_]+", re.UNICODE)

_STOP = frozenset(
    """
    a an the is are am i me my you your we our they them to of in on at for
    with from about how why what when where which who please tell explain
    do does did can could would should and or but if then
    आहे आहेत मी मला माझा तुम्ही तुमचा काय कसे कसा आणि मध्ये वर
    है हैं मैं मुझे मेरा आप क्या कैसे कहाँ और में पर को से का की के
    """.split()
)


def _tokens(text: str) -> set[str]:
    out: set[str] = set()
    for raw in (text or "").split():
        t = raw.strip(" \t\r\n.,;:!?\"'()[]{}<>|/\\…“”‘’।॥·-–—").casefold()
        if len(t) > 1 and t not in _STOP:
            out.add(t)
    # Also collect unicode word pieces for scripts where spaces are sparse.
    for m in _WORD.findall(text or ""):
        t = m.casefold()
        if len(t) > 1 and t not in _STOP:
            out.add(t)
    return out


_STEP_COPY = {
    "en": {
        "understand": ("Understand the question", "Restate what is being asked."),
        "gather": ("Gather key points", "List facts or constraints that matter."),
        "work": ("Work through the steps", "Reason toward an answer without skipping."),
        "check": ("Check the answer", "Verify it addresses the question and avoids false claims."),
        "compare": ("Compare the options", "Note similarities and differences."),
        "explain": ("Explain the cause", "Connect cause and effect clearly."),
        "list": ("List the items", "Enumerate the required points in order."),
    },
    "hi": {
        "understand": ("प्रश्न समझें", "पूछा गया विषय स्पष्ट करें।"),
        "gather": ("मुख्य बिंदु इकट्ठा करें", "ज़रूरी तथ्य या शर्तें लिखें।"),
        "work": ("चरणबद्ध समाधान", "बिना छलांग के उत्तर तक पहुँचें।"),
        "check": ("उत्तर जाँचें", "प्रश्न का जवाब है और झूठा दावा नहीं है।"),
        "compare": ("विकल्पों की तुलना", "समानता और अंतर लिखें।"),
        "explain": ("कारण समझाएँ", "कारण और परिणाम जोड़ें।"),
        "list": ("सूची बनाएँ", "आवश्यक बिंदु क्रम से लिखें।"),
    },
    "mr": {
        "understand": ("प्रश्न समजून घ्या", "काय विचारले आहे ते स्पष्ट करा."),
        "gather": ("मुख्य मुद्दे गोळा करा", "गरजेचे तथ्य किंवा अटी लिहा."),
        "work": ("टप्प्याटप्प्याने उत्तर", "उडी न मारता उत्तर तयार करा."),
        "check": ("उत्तर तपासा", "प्रश्नाला उत्तर देते आणि खोटा दावा नाही."),
        "compare": ("पर्याय तुलना", "साम्य आणि फरक लिहा."),
        "explain": ("कारण स्पष्ट करा", "कारण आणि परिणाम जोडा."),
        "list": ("यादी करा", "गरजेचे मुद्दे क्रमाने लिहा."),
    },
}


def _copy(language: str, key: str) -> tuple[str, str]:
    table = _STEP_COPY.get(language) or _STEP_COPY["en"]
    return table.get(key) or _STEP_COPY["en"][key]


def _repeats_itself(answer: str, window: int = 5, limit: int = 3) -> bool:
    """True when the same short sequence comes back again and again.

    Counting words rather than characters keeps this cheap and language-agnostic:
    a repeated five-word run three times is a loop, not emphasis.
    """
    words = answer.split()
    if len(words) < window * limit:
        return False

    seen: dict[tuple[str, ...], int] = {}
    for start in range(len(words) - window + 1):
        chunk = tuple(words[start:start + window])
        seen[chunk] = seen.get(chunk, 0) + 1
        if seen[chunk] >= limit:
            return True

    return False


class ReasoningEngine:
    """Plan steps and self-check answers without claiming a trained brain."""

    def plan(self, question: str, language: str = "en") -> ReasoningPlan:
        text = (question or "").strip()
        lang = (language or "en").strip().lower()
        if lang not in _STEP_COPY:
            lang = "en"
        if not text:
            return ReasoningPlan(question="", language=lang, steps=())

        lowered = text.casefold()
        keys: list[str] = ["understand"]

        if any(w in lowered for w in ("compare", " vs ", "versus", "तुलना", "फरक", "अंतर")):
            keys.extend(["compare", "check"])
        elif any(w in lowered for w in ("why", "कारण", "क्यों", "कायम", "why ")):
            keys.extend(["gather", "explain", "check"])
        elif any(
            w in lowered
            for w in ("list", "steps", "how", "कसे", "कसा", "कशी", "कसे ", "कैसे", "कैसे ")
        ) or text.rstrip().endswith("?"):
            keys.extend(["gather", "work", "check"])
        else:
            keys.extend(["gather", "work", "check"])

        # de-dupe preserving order
        seen: set[str] = set()
        ordered: list[str] = []
        for key in keys:
            if key not in seen:
                seen.add(key)
                ordered.append(key)

        steps: list[ReasoningStep] = []
        for i, key in enumerate(ordered, start=1):
            title, detail = _copy(lang, key)
            steps.append(ReasoningStep(index=i, title=title, detail=detail))

        return ReasoningPlan(
            question=text,
            language=lang,
            steps=tuple(steps),
        )

    def format_plan(self, plan: ReasoningPlan) -> str:
        if not plan.steps:
            return ""
        lines = [f"{step.index}. {step.title} — {step.detail}" for step in plan.steps]
        return "\n".join(lines)

    def self_check(
        self,
        question: str,
        answer: str,
        language: str = "en",
        given_facts: str = "",
    ) -> SelfCheckResult:
        q = (question or "").strip()
        a = (answer or "").strip()
        issues: list[str] = []

        if not a:
            issues.append("Answer is empty.")
            return SelfCheckResult(
                ok=False,
                issues=tuple(issues),
                revised_hint="Provide a direct answer to the question.",
            )

        if _ACTION_CLAIM.search(a):
            issues.append(
                "Answer claims a completed external action (transfer/send/delete) "
                "without an approval path."
            )

        q_tokens = _tokens(q)
        a_tokens = _tokens(a)
        if q_tokens and a_tokens:
            overlap = q_tokens & a_tokens
            # Very low overlap on a content question → likely off-topic.
            if len(q_tokens) >= 2 and len(overlap) == 0 and len(a.split()) >= 4:
                issues.append("Answer does not share content tokens with the question.")

        if len(a) < 8 and len(q) > 40:
            issues.append("Answer is too thin for a detailed question.")

        # A small model can fall into a loop and repeat one phrase until the
        # cap: the answer looks long and says nothing. Catch that by shape.
        if _repeats_itself(a):
            issues.append("Answer repeats itself instead of finishing.")

        # If it was handed facts and used none of them, say so: a small model
        # often answers from habit while the right answer sat in the context.
        fact_tokens = _tokens(given_facts) if given_facts else set()
        if fact_tokens and a_tokens and not (fact_tokens & a_tokens):
            issues.append("Answer does not use the facts it was given.")

        # The other direction: an answer that says "according to the documents"
        # when it was handed nothing is a claim with nothing behind it.
        if not fact_tokens and _SOURCE_CLAIM.search(a):
            issues.append("Answer cites a source although none was given.")

        if _MIND_READING.search(a):
            issues.append(
                "Answer claims to sense a feeling, a thought or a heartbeat. "
                "Ask instead of claiming."
            )

        # Certainty without a fact behind it is a guess wearing a suit.
        if not fact_tokens and _CERTAIN.search(a):
            issues.append(
                "Answer claims certainty although no fact was given; say it is uncertain."
            )

        ok = not issues
        hint = None
        if not ok:
            hint = "Revise to answer the question directly and avoid unverified action claims."
        return SelfCheckResult(ok=ok, issues=tuple(issues), revised_hint=hint)

    def run(
        self,
        question: str,
        language: str = "en",
        generate_fn: GenerateFn | None = None,
    ) -> ReasoningResult:
        plan = self.plan(question, language=language)
        used_provider = False
        draft = ""

        if generate_fn is not None and plan.steps:
            prompt = self._build_prompt(plan)
            try:
                raw = generate_fn(prompt, language)
            except Exception:
                raw = None
            if raw:
                draft = raw.strip()
                used_provider = True

        if not draft:
            draft = self._stub_answer(plan)
            used_provider = False

        check = self.self_check(plan.question, draft, language=language)
        final = draft
        if not check.ok and check.revised_hint:
            # Honest prefix: do not invent a better factual answer without a model.
            notice = {
                "en": "Self-check flags: ",
                "hi": "स्व-जाँच चेतावनी: ",
                "mr": "स्व-तपासणी इशारे: ",
            }.get(plan.language, "Self-check flags: ")
            final = draft + "\n\n" + notice + "; ".join(check.issues)

        return ReasoningResult(
            plan=plan,
            draft_answer=draft,
            final_answer=final,
            check=check,
            used_provider=used_provider,
        )

    def _build_prompt(self, plan: ReasoningPlan) -> str:
        steps = self.format_plan(plan)
        return (
            f"Question: {plan.question}\n"
            f"Language: {plan.language}\n"
            f"Reasoning steps:\n{steps}\n"
            "Answer the question following the steps. "
            "Do not claim you executed external actions."
        )

    def _stub_answer(self, plan: ReasoningPlan) -> str:
        if not plan.question:
            return ""
        stubs = {
            "en": (
                "I can outline steps for this, but a full reasoned answer needs "
                "the local AI provider or a trained Tazvera model. "
                f"Plan has {len(plan.steps)} steps."
            ),
            "hi": (
                "मैं चरण बता सकता/सकती हूँ, पर पूरा तर्कसंगत उत्तर स्थानीय "
                "AI provider या प्रशिक्षित Tazvera मॉडल से आएगा। "
                f"योजना में {len(plan.steps)} चरण हैं।"
            ),
            "mr": (
                "मी टप्पे सांगू शकतो, पण पूर्ण तर्कसंगत उत्तर स्थानिक "
                "AI provider किंवा प्रशिक्षित Tazvera मॉडेलकडून येईल. "
                f"योजनेत {len(plan.steps)} टप्पे आहेत."
            ),
        }
        return stubs.get(plan.language, stubs["en"])
