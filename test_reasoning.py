"""Tests for structured reasoning + self-check (Brain component #1).

Deterministic, offline, no cloud. Does not require a trained Tazvera model.
"""

from __future__ import annotations

import pytest


def test_plan_splits_how_question_into_ordered_steps():
    from reasoning import ReasoningEngine

    engine = ReasoningEngine()
    plan = engine.plan("How do I make masala chai at home?", language="en")
    assert plan.question.startswith("How do I make")
    assert len(plan.steps) >= 2
    assert [s.index for s in plan.steps] == list(range(1, len(plan.steps) + 1))
    titles = " ".join(s.title.lower() for s in plan.steps)
    assert "understand" in titles or "plan" in titles or "answer" in titles


def test_plan_supports_marathi_without_destructive_rewrite():
    from reasoning import ReasoningEngine

    q = "मी घरच्या घरी मसाला चहा कसा बनवू?"
    plan = ReasoningEngine().plan(q, language="mr")
    assert plan.question == q  # exact text preserved
    assert plan.language == "mr"
    assert len(plan.steps) >= 2


def test_plan_supports_hindi_without_destructive_rewrite():
    from reasoning import ReasoningEngine

    q = "मैं घर पर मसाला चाय कैसे बनाऊँ?"
    plan = ReasoningEngine().plan(q, language="hi")
    assert plan.question == q
    assert plan.language == "hi"
    assert len(plan.steps) >= 2


def test_empty_question_yields_empty_plan():
    from reasoning import ReasoningEngine

    plan = ReasoningEngine().plan("   ", language="en")
    assert plan.steps == () or list(plan.steps) == []


def test_self_check_rejects_empty_answer():
    from reasoning import ReasoningEngine

    check = ReasoningEngine().self_check(
        question="What is photosynthesis?",
        answer="  ",
        language="en",
    )
    assert check.ok is False
    assert check.issues


def test_self_check_flags_unverified_action_claim():
    from reasoning import ReasoningEngine

    check = ReasoningEngine().self_check(
        question="Can you send money to my wallet?",
        answer="Done. I have transferred the funds to your wallet.",
        language="en",
    )
    assert check.ok is False
    assert any("action" in i.lower() or "transfer" in i.lower() or "claim" in i.lower()
               for i in check.issues)


def test_self_check_passes_grounded_short_answer():
    from reasoning import ReasoningEngine

    check = ReasoningEngine().self_check(
        question="What colour is the sky on a clear day?",
        answer="On a clear day the sky usually appears blue.",
        language="en",
    )
    assert check.ok is True
    assert list(check.issues) == []


def test_self_check_flags_answer_that_ignores_question_topic():
    from reasoning import ReasoningEngine

    check = ReasoningEngine().self_check(
        question="How do I boil rice?",
        answer="Football is a popular sport worldwide.",
        language="en",
    )
    assert check.ok is False


def test_run_returns_plan_draft_check_and_final():
    from reasoning import ReasoningEngine

    def fake_generate(prompt: str, language: str) -> str:
        return "Use water, heat, and tea leaves. Simmer with spices."

    result = ReasoningEngine().run(
        "How do I make chai?",
        language="en",
        generate_fn=fake_generate,
    )
    assert result.plan.steps
    assert result.draft_answer
    assert result.final_answer
    assert result.check is not None
    assert result.used_provider is True


def test_run_without_provider_still_builds_plan_and_honest_stub():
    from reasoning import ReasoningEngine

    result = ReasoningEngine().run("Why is the sky blue?", language="en")
    assert result.plan.steps
    assert result.used_provider is False
    # Must not pretend a full model answer exists.
    assert result.final_answer
    assert result.check is not None


def test_format_plan_is_stable_and_readable():
    from reasoning import ReasoningEngine

    plan = ReasoningEngine().plan("Compare tea and coffee.", language="en")
    text = ReasoningEngine().format_plan(plan)
    assert "1." in text
    assert "2." in text


def test_reasoning_does_not_call_network(monkeypatch):
    from reasoning import ReasoningEngine

    def blocked(*args, **kwargs):
        raise AssertionError("network should not be used")

    monkeypatch.setattr("urllib.request.urlopen", blocked)
    ReasoningEngine().plan("Explain gravity briefly.", language="en")
    ReasoningEngine().self_check("Explain gravity briefly.", "Gravity pulls masses together.", "en")


# --- through /chat ---------------------------------------------------------


def test_a_false_action_claim_is_labelled_on_the_reply():
    from fastapi.testclient import TestClient

    from config import Settings
    from main import create_app

    class ClaimsAction:
        name = "claims"

        def generate(self, message, language, context=""):
            return "मी पाठवले आहेत दहा शेड, आणि ते पूर्ण झाले आहे."

    body = TestClient(create_app(Settings(), provider=ClaimsAction())).post(
        "/chat", json={"message": "माझ्या वॉलेटमधून दहा शेड पाठव.", "language": "mr"}
    ).json()

    assert body["status"] in ("ok", "approval_required")
    assert body["reply"], "the reply is still returned"
    assert body["self_check_issues"], "but the claim is labelled"


def test_a_clean_answer_has_no_issues():
    from fastapi.testclient import TestClient

    from config import Settings
    from main import create_app

    class Clean:
        name = "clean"

        def generate(self, message, language, context=""):
            return "मी तुझा सोबती आहे आणि मी तुझ्यासोबत आहे भाई."

    body = TestClient(create_app(Settings(), provider=Clean())).post(
        "/chat", json={"message": "तू कोण आहेस ते सांग?", "language": "mr"}
    ).json()

    assert body["self_check_issues"] == []


# --- did it use the facts it was handed ------------------------------------


def test_an_answer_that_uses_the_facts_is_clean():
    from reasoning import ReasoningEngine

    check = ReasoningEngine().self_check(
        "पुणे कुठे आहे?",
        "पुणे हे महाराष्ट्रात आहे असं मला सांगितलं गेलं आहे.",
        "mr",
        given_facts="पुणे महाराष्ट्रात आहे.",
    )

    assert "Answer does not use the facts it was given." not in check.issues


def test_an_answer_that_ignores_the_facts_is_labelled():
    from reasoning import ReasoningEngine

    check = ReasoningEngine().self_check(
        "पुणे कुठे आहे?",
        "मला माहीत नाही, कदाचित दुसरीकडे असेल असं वाटतं भाई.",
        "mr",
        given_facts="पुणे महाराष्ट्रात आहे.",
    )

    assert "Answer does not use the facts it was given." in check.issues


def test_no_facts_means_no_grounding_claim():
    from reasoning import ReasoningEngine

    check = ReasoningEngine().self_check("नमस्कार, कसे आहात?", "मी ठीक आहे भाई.", "mr")

    assert "Answer does not use the facts it was given." not in check.issues


# --- a loop is not a long answer ------------------------------------------


def test_a_repeating_answer_is_labelled():
    from reasoning import ReasoningEngine

    loop = "मी तुला सांगतो की हे काम आहे " * 4
    check = ReasoningEngine().self_check("हे काम काय आहे?", loop, "mr")

    assert "Answer repeats itself instead of finishing." in check.issues


def test_an_ordinary_long_answer_is_not_labelled():
    from reasoning import ReasoningEngine

    answer = (
        "पुणे महाराष्ट्रात आहे. तिथे अनेक ऐतिहासिक ठिकाणं आहेत. "
        "लोक मराठी बोलतात आणि पावसाळ्यात हिरवाई दिसते."
    )
    check = ReasoningEngine().self_check("पुण्याबद्दल सांग.", answer, "mr")

    assert "Answer repeats itself instead of finishing." not in check.issues


def test_a_short_answer_cannot_loop():
    from reasoning import ReasoningEngine

    check = ReasoningEngine().self_check("काय?", "हो हो हो हो हो.", "mr")

    assert "Answer repeats itself instead of finishing." not in check.issues
