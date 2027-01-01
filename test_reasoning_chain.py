"""Tests for reasoning_chain: the split, the grounding and the honest gaps."""

import unittest
from dataclasses import dataclass

import reasoning_chain as rc


@dataclass(frozen=True)
class Entry:
    """A knowledge entry as the reasoner reads it."""

    id: str
    title: str
    body: str
    source: str = ""


class FakeBase:
    """A tiny stand-in for KnowledgeBase: search by shared words."""

    def __init__(self, entries):
        self._entries = list(entries)

    def current(self):
        return list(self._entries)

    def search(self, query, limit=3):
        words = {w.lower() for w in rc._WORD.findall(query or "")}
        scored = []
        for entry in self._entries:
            text = f"{entry.title} {entry.body}".lower()
            hits = sum(1 for w in words if w and w in text)
            if hits:
                scored.append((hits, entry))
        scored.sort(key=lambda pair: -pair[0])
        return [entry for _, entry in scored[:limit]]

    def conflicts_among(self, hits):
        return []


class SplitTests(unittest.TestCase):
    def test_one_question_stays_one_step(self):
        self.assertEqual(rc.decompose("What is TZV?"), ["What is TZV"])

    def test_two_questions_split_at_the_question_mark(self):
        parts = rc.decompose("What is TZV? Who made it?")
        self.assertEqual(parts, ["What is TZV", "Who made it"])

    def test_and_with_a_second_question_word_splits(self):
        parts = rc.decompose("What is TZV and who made it?")
        self.assertEqual(parts, ["What is TZV", "who made it"])

    def test_and_without_a_question_word_does_not_split(self):
        parts = rc.decompose("Tell me about the wallet and its shield")
        self.assertEqual(len(parts), 1)

    def test_marathi_and_splits(self):
        parts = rc.decompose("TZV काय आहे आणि तो कोणी बनवला?")
        self.assertEqual(parts, ["TZV काय आहे", "तो कोणी बनवला"])

    def test_hindi_and_splits(self):
        parts = rc.decompose("TZV क्या है और किसने बनाया?")
        self.assertEqual(parts, ["TZV क्या है", "किसने बनाया"])

    def test_empty_question_gives_no_steps(self):
        self.assertEqual(rc.decompose("   "), [])
        self.assertEqual(rc.decompose("?"), [])

    def test_polite_wrapper_is_stripped(self):
        self.assertEqual(rc.strip_question("मला सांगा TZV काय आहे?"), "TZV काय आहे")
        self.assertEqual(rc.strip_question("Please tell me what is TZV?"), "what is TZV")

    def test_strip_leaves_a_plain_question_alone(self):
        self.assertEqual(rc.strip_question("What is TZV"), "What is TZV")


class LanguageTests(unittest.TestCase):
    def test_english(self):
        self.assertEqual(rc._language_of("What is TZV"), "en")

    def test_marathi(self):
        self.assertEqual(rc._language_of("TZV काय आहे"), "mr")

    def test_hindi(self):
        self.assertEqual(rc._language_of("TZV क्या है"), "hi")


class AnswerTests(unittest.TestCase):
    def setUp(self):
        self.base = FakeBase(
            [
                Entry("k1", "TZV supply", "TZV supply is 1000000000", "tazvera-chain"),
                Entry("k2", "TZV contract", "contract 0x4cC2d29b", "tazvera-wallet"),
                Entry("k3", "Wallet shield", "shield warns about scam addresses", "wallet"),
            ]
        )
        self.reasoner = rc.Reasoner(self.base)

    def test_grounded_question_is_answered_with_its_source(self):
        result = self.reasoner.answer("What is the TZV supply?")
        self.assertTrue(result.complete)
        self.assertEqual(len(result.steps), 1)
        self.assertEqual(result.steps[0].status, "grounded")
        self.assertIn("TZV supply", result.text)
        self.assertIn("tazvera-chain", result.text)

    def test_two_parts_both_grounded(self):
        result = self.reasoner.answer("What is TZV supply? Where is the TZV contract?")
        self.assertEqual(len(result.steps), 2)
        self.assertTrue(all(step.is_grounded for step in result.steps))
        self.assertTrue(result.complete)
        self.assertEqual(len(result.evidence_ids()), 2)

    def test_a_part_with_no_fact_is_said_out_loud(self):
        result = self.reasoner.answer("What is TZV supply? Who is the mayor of Pune?")
        self.assertFalse(result.complete)
        self.assertEqual(len(result.missing), 1)
        self.assertIn("mayor", result.missing[0])
        self.assertIn("do not have a checked fact", result.text)

    def test_nothing_known_gives_the_honest_line(self):
        result = self.reasoner.answer("Who is the mayor of Pune?")
        self.assertFalse(result.complete)
        self.assertIn("do not have a checked fact", result.text)

    def test_marathi_answer_is_in_marathi(self):
        result = self.reasoner.answer("TZV supply किती आहे?")
        self.assertEqual(result.language, "mr")
        self.assertIn("माहितीवरून", result.text)

    def test_hindi_answer_is_in_hindi(self):
        result = self.reasoner.answer("TZV supply कितनी है?")
        self.assertEqual(result.language, "hi")
        self.assertIn("तथ्यों के अनुसार", result.text)

    def test_answer_text_never_mentions_a_step_without_evidence(self):
        result = self.reasoner.answer("What is TZV supply? Who is the mayor of Pune?")
        self.assertNotIn("mayor of Pune —", result.text)

    def test_evidence_ids_are_unique(self):
        result = self.reasoner.answer("TZV supply? TZV supply again?")
        ids = result.evidence_ids()
        self.assertEqual(len(ids), len(set(ids)))

    def test_a_broken_store_gives_no_made_up_answer(self):
        class Broken:
            def search(self, query, limit=3):
                raise RuntimeError("store is gone")

            def current(self):
                return []

            def conflicts_among(self, hits):
                return []

        result = rc.Reasoner(Broken()).answer("What is TZV supply?")
        self.assertFalse(result.complete)
        self.assertIn("do not have a checked fact", result.text)

    def test_limit_one_keeps_a_step_grounded(self):
        reasoner = rc.Reasoner(self.base, limit=1)
        result = reasoner.answer("What is the TZV supply?")
        self.assertEqual(result.steps[0].status, "grounded")

    def test_conflict_is_reported_in_the_text(self):
        class ConflictBase(FakeBase):
            def conflicts_among(self, hits):
                return [{"title": "TZV supply"}]

        base = ConflictBase(
            [
                Entry("k1", "TZV supply", "TZV supply is 1000000000", "chain"),
                Entry("k2", "TZV supply old", "TZV supply is 500", "old note"),
            ]
        )
        result = rc.Reasoner(base).answer("What is the TZV supply?")
        self.assertEqual(result.conflicts, ["TZV supply"])
        self.assertIn("disagree", result.text)

    def test_language_can_be_forced(self):
        result = rc.Reasoner(self.base, language="en").answer("TZV supply किती आहे?")
        self.assertEqual(result.language, "en")


class VerifyTests(unittest.TestCase):
    def setUp(self):
        self.hits = [Entry("k1", "TZV supply", "TZV supply is 1000000000", "chain")]

    def test_a_supported_sentence(self):
        out = rc.verify("The TZV supply is fixed.", self.hits)
        self.assertEqual(len(out), 1)
        self.assertTrue(out[0]["supported"])
        self.assertEqual(out[0]["by"], ["k1"])

    def test_an_unsupported_sentence_is_found(self):
        out = rc.verify("The TZV supply is fixed. The mayor of Pune is someone.", self.hits)
        self.assertEqual(len(out), 2)
        self.assertFalse(out[1]["supported"])

    def test_unsupported_returns_only_the_bad_sentence(self):
        bad = rc.unsupported("TZV supply is fixed. Bananas are blue.", self.hits)
        self.assertEqual(len(bad), 1)
        self.assertIn("Bananas", bad[0])

    def test_no_hits_means_nothing_is_supported(self):
        out = rc.verify("TZV supply is fixed.", [])
        self.assertFalse(out[0]["supported"])

    def test_sentences_split_on_marathi_danda(self):
        parts = rc.sentences("पहिले वाक्य। दुसरे वाक्य।")
        self.assertEqual(len(parts), 2)


class TimeoutAndQuietTests(unittest.TestCase):
    def test_reasoner_never_writes_to_the_base(self):
        base = FakeBase([Entry("k1", "TZV supply", "TZV supply is 1000000000", "chain")])
        before = list(base.current())
        rc.Reasoner(base).answer("What is TZV supply?")
        self.assertEqual(list(base.current()), before)

    def test_answer_is_deterministic(self):
        base = FakeBase([Entry("k1", "TZV supply", "TZV supply is 1000000000", "chain")])
        first = rc.Reasoner(base).answer("What is TZV supply? Where is TZV contract?").text
        second = rc.Reasoner(base).answer("What is TZV supply? Where is TZV contract?").text
        self.assertEqual(first, second)


class HelperTests(unittest.TestCase):
    def setUp(self):
        self.base = FakeBase(
            [
                Entry("k1", "TZV supply", "TZV supply is 1000000000", "tazvera-chain"),
                Entry("k2", "Wallet shield", "shield warns about scam addresses", "wallet"),
            ]
        )

    def test_summary_counts_the_steps(self):
        result = rc.Reasoner(self.base).answer("What is TZV supply? Who is the mayor of Pune?")
        info = rc.summary(result)
        self.assertEqual(info["steps"], 2)
        self.assertEqual(info["grounded"], 1)
        self.assertFalse(info["complete"])
        self.assertEqual(len(info["missing"]), 1)
        self.assertEqual(info["language"], "en")
        self.assertEqual(info["evidence"], ["k1"])

    def test_summary_of_a_complete_answer(self):
        result = rc.Reasoner(self.base).answer("What is TZV supply?")
        info = rc.summary(result)
        self.assertTrue(info["complete"])
        self.assertEqual(info["missing"], [])

    def test_report_names_every_step(self):
        result = rc.Reasoner(self.base).answer("What is TZV supply? Who is the mayor of Pune?")
        text = rc.report(result)
        self.assertIn("[ok]", text)
        self.assertIn("[none]", text)
        self.assertIn("TZV supply", text)
        self.assertIn("missing: 1", text)

    def test_report_of_a_complete_answer_has_no_missing_line(self):
        result = rc.Reasoner(self.base).answer("What is TZV supply?")
        self.assertNotIn("missing:", rc.report(result))

    def test_answer_with_is_the_same_as_a_reasoner(self):
        direct = rc.answer_with(self.base, "What is TZV supply?")
        kept = rc.Reasoner(self.base).answer("What is TZV supply?")
        self.assertEqual(direct.text, kept.text)
        self.assertEqual(direct.evidence_ids(), kept.evidence_ids())

    def test_answer_with_a_forced_language(self):
        result = rc.answer_with(self.base, "What is TZV supply?", language="hi")
        self.assertEqual(result.language, "hi")
        self.assertIn("तथ्यों के अनुसार", result.text)

    def test_check_answer_finds_the_sentence_without_a_fact(self):
        out = rc.check_answer("The TZV supply is fixed. Bananas are blue.", self.base, "TZV supply")
        self.assertEqual(out["sentences"], 2)
        self.assertEqual(out["supported"], 1)
        self.assertEqual(len(out["unsupported"]), 1)
        self.assertIn("Bananas", out["unsupported"][0])
        self.assertIn("k1", out["facts"])

    def test_check_answer_without_a_query_uses_the_answer(self):
        out = rc.check_answer("TZV supply is fixed.", self.base)
        self.assertEqual(out["sentences"], 1)
        self.assertTrue(out["supported"] >= 1)

    def test_check_answer_survives_a_broken_store(self):
        class Broken:
            def search(self, query, limit=3):
                raise RuntimeError("gone")

        out = rc.check_answer("TZV supply is fixed.", Broken())
        self.assertEqual(out["facts"], [])
        self.assertEqual(len(out["unsupported"]), 1)

    def test_check_answer_on_an_empty_answer(self):
        out = rc.check_answer("", self.base, "TZV supply")
        self.assertEqual(out["sentences"], 0)
        self.assertEqual(out["unsupported"], [])

    def test_the_marathi_missing_line_names_the_part(self):
        result = rc.Reasoner(self.base).answer("TZV supply किती आहे? पुण्याचा महापौर कोण आहे?")
        self.assertEqual(result.language, "mr")
        self.assertTrue(result.missing)
        self.assertIn("माझ्याकडे नाही", result.text)

    def test_hindi_missing_line_names_the_part(self):
        result = rc.Reasoner(self.base).answer("TZV supply कितनी है? पुणे के मेयर कौन हैं?")
        self.assertEqual(result.language, "hi")
        self.assertTrue(result.missing)
        self.assertIn("मेरे पास नहीं है", result.text)

    def test_a_three_part_question_keeps_its_order(self):
        result = rc.Reasoner(self.base).answer(
            "What is TZV supply? Where is the TZV contract? Who is the mayor of Pune?"
        )
        self.assertEqual([step.index for step in result.steps], [1, 2, 3])
        self.assertEqual(result.steps[0].question, "What is TZV supply")
        self.assertEqual(result.steps[2].status, "ungrounded")

    def test_evidence_lines_carry_the_source(self):
        result = rc.Reasoner(self.base).answer("What is TZV supply?")
        line = result.steps[0].evidence[0].line()
        self.assertIn("tazvera-chain", line)

    def test_grounded_line_without_a_source(self):
        base = FakeBase([Entry("k1", "TZV supply", "TZV supply is 1000000000")])
        result = rc.Reasoner(base).answer("What is TZV supply?")
        self.assertEqual(result.steps[0].evidence[0].line(), "TZV supply is 1000000000")


class MoreSplitTests(unittest.TestCase):
    def test_a_comma_starts_a_new_part(self):
        parts = rc.decompose("What is TZV, and who made it?")
        self.assertEqual(len(parts), 2)

    def test_a_dash_starts_a_new_part(self):
        parts = rc.decompose("TZV supply – what is it?")
        self.assertEqual(len(parts), 2)

    def test_a_semicolon_starts_a_new_part(self):
        parts = rc.decompose("What is TZV; who made it?")
        self.assertEqual(len(parts), 2)

    def test_a_long_clause_is_not_cut(self):
        long_question = " ".join(["word"] * 60) + "?"
        self.assertEqual(len(rc.decompose(long_question)), 1)

    def test_a_question_with_only_a_joiner_gives_no_step(self):
        self.assertEqual(rc.decompose("and"), [])

    def test_three_parts_in_marathi(self):
        parts = rc.decompose("TZV काय आहे? तो कोणी बनवला? तो कुठे आहे?")
        self.assertEqual(len(parts), 3)

    def test_spacing_is_normalised(self):
        self.assertEqual(rc.decompose("What   is   TZV ?"), ["What is TZV"])

    def test_strip_question_removes_a_leading_then(self):
        self.assertEqual(rc.strip_question("Then what is TZV?"), "what is TZV")

    def test_strip_question_removes_a_hindi_opener(self):
        self.assertEqual(rc.strip_question("बताइए TZV क्या है?"), "TZV क्या है")

    def test_strip_question_on_an_empty_string(self):
        self.assertEqual(rc.strip_question(""), "")


class StepShapeTests(unittest.TestCase):
    def test_a_step_reports_whether_it_is_grounded(self):
        base = FakeBase([Entry("k1", "TZV supply", "TZV supply is 1000000000", "chain")])
        result = rc.Reasoner(base).answer("What is TZV supply?")
        step = result.steps[0]
        self.assertTrue(step.is_grounded)
        self.assertFalse(step.is_ungrounded)
        self.assertEqual(step.index, 1)

    def test_an_ungrounded_step_has_no_evidence(self):
        base = FakeBase([Entry("k1", "TZV supply", "TZV supply is 1000000000", "chain")])
        result = rc.Reasoner(base).answer("Who is the mayor of Pune?")
        self.assertEqual(result.steps[0].evidence, [])
        self.assertTrue(result.steps[0].is_ungrounded)

    def test_a_partial_step_says_so(self):
        base = FakeBase(
            [
                Entry("k1", "TZV supply", "TZV supply is 1000000000", "chain"),
                Entry("k2", "TZV supply", "TZV supply is 1000000000", "wallet"),
            ]
        )
        result = rc.Reasoner(base).answer("What is TZV supply?")
        self.assertEqual(result.steps[0].status, "partial")
        self.assertIn("more than one", result.steps[0].note)
        self.assertEqual(len(result.steps[0].evidence), 2)

    def test_grounded_steps_lists_only_the_grounded_ones(self):
        base = FakeBase([Entry("k1", "TZV supply", "TZV supply is 1000000000", "chain")])
        result = rc.Reasoner(base).answer("What is TZV supply? Who is the mayor of Pune?")
        self.assertEqual(len(result.grounded_steps), 1)
        self.assertEqual(result.grounded_steps[0].index, 1)

    def test_keywords_drop_the_question_words(self):
        words = rc._keywords("What is the TZV supply?")
        self.assertNotIn("what", words)
        self.assertIn("tzv", words)
        self.assertIn("supply", words)

    def test_keywords_of_an_empty_text(self):
        self.assertEqual(rc._keywords(""), set())

    def test_sentences_of_an_empty_answer(self):
        self.assertEqual(rc.sentences(""), [])

    def test_sentences_keep_the_question_mark(self):
        self.assertEqual(rc.sentences("Is it fixed?"), ["Is it fixed?"])

    def test_one_shared_word_is_not_enough_to_ground_a_step(self):
        base = FakeBase(
            [Entry("k1", "Wallet send guide", "The wallet can send coins securely.", "wallet")]
        )
        result = rc.Reasoner(base).answer("Who maintains Wallet?")
        self.assertFalse(result.complete)
        self.assertEqual(result.steps[0].status, "ungrounded")


if __name__ == "__main__":
    unittest.main()
