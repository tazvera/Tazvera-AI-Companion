"""Tests for conflict_check: the numbers, the denial, and what is left unknown."""

import unittest
from dataclasses import dataclass

import conflict_check as cc


@dataclass(frozen=True)
class Entry:
    id: str
    title: str
    body: str


class FakeKB:
    def __init__(self, entries):
        self._entries = list(entries)

    def current(self):
        return list(self._entries)


class NumberTests(unittest.TestCase):
    def test_a_plain_number(self):
        self.assertEqual(cc.numbers("TZV supply is 1000000000"), [("1000000000", "")])

    def test_commas_are_dropped(self):
        self.assertEqual(cc.numbers("1,000,000,000 TZV"), [("1000000000", "tzv")])

    def test_a_unit_after_the_number(self):
        self.assertEqual(cc.numbers("500 tzv were locked"), [("500", "tzv")])

    def test_a_currency_before_the_number(self):
        self.assertEqual(cc.numbers("₹32,881 in the account"), [("32881", "₹")])

    def test_a_percent_unit(self):
        self.assertEqual(cc.numbers("45% is locked"), [("45", "%")])

    def test_two_numbers_in_one_sentence(self):
        self.assertEqual(len(cc.numbers("9 am and 8 pm")), 2)

    def test_a_decimal(self):
        self.assertEqual(cc.numbers("fee is 0.001")[0][0], "0.001")

    def test_no_number_at_all(self):
        self.assertEqual(cc.numbers("no digits here"), [])

    def test_a_number_inside_a_word_is_not_taken(self):
        self.assertEqual(cc.numbers("abc123def"), [])

    def test_the_time_unit_is_marathi(self):
        self.assertEqual(cc.numbers("9 वाजता")[0], ("9", "वाजता"))

    def test_the_hindi_time_unit(self):
        self.assertEqual(cc.numbers("9 बजे")[0], ("9", "बजे"))

    def test_number_table_prints_one_per_line(self):
        self.assertEqual(cc.number_table("1,000,000,000 TZV"), ["1000000000 tzv"])

    def test_has_numbers(self):
        self.assertTrue(cc.has_numbers("there are 4 validators"))
        self.assertFalse(cc.has_numbers("there are some validators"))


class PolarityTests(unittest.TestCase):
    def test_a_plain_statement_is_not_negative(self):
        self.assertFalse(cc.polarity("TZV supply is fixed"))

    def test_english_denial(self):
        self.assertTrue(cc.polarity("TZV is not for sale"))

    def test_marathi_denial(self):
        self.assertTrue(cc.polarity("TZV विक्रीसाठी नाही"))

    def test_hindi_denial(self):
        self.assertTrue(cc.polarity("TZV बिक्री के लिए नहीं है"))

    def test_never_is_a_denial(self):
        self.assertTrue(cc.polarity("TZV never had a presale"))

    def test_a_marathi_statement_is_not_negative(self):
        self.assertFalse(cc.polarity("TZV ची पुरवठा मर्यादित आहे"))


class ReadTests(unittest.TestCase):
    def test_a_statement_carries_its_numbers(self):
        statement = cc.read("The supply is 1,000,000,000 TZV")
        self.assertEqual(statement.value, "1000000000 tzv")
        self.assertFalse(statement.negative)

    def test_a_question_is_recognised(self):
        self.assertTrue(cc.read("What is TZV?").is_question)
        self.assertTrue(cc.read("TZV काय आहे?").is_question)
        self.assertTrue(cc.read("क्या TZV बिकता है?").is_question)

    def test_a_statement_is_not_a_question(self):
        self.assertFalse(cc.read("TZV supply is fixed.").is_question)

    def test_the_line_shows_the_value(self):
        self.assertIn("1000000000 tzv", cc.read("1,000,000,000 TZV").line())

    def test_the_line_without_a_number_is_the_text(self):
        self.assertEqual(cc.read("TZV is fixed").line(), "TZV is fixed")

    def test_shared_words_drop_the_stop_words(self):
        words = cc.shared_words("TZV supply is fixed", "the supply is a fact")
        self.assertIn("supply", words)
        self.assertNotIn("is", words)
        self.assertNotIn("the", words)

    def test_shared_words_of_unrelated_text(self):
        self.assertEqual(cc.shared_words("banana", "orange"), set())


class CompareTests(unittest.TestCase):
    def test_the_same_number_is_the_same(self):
        finding = cc.compare(cc.read("supply is 1000000000 TZV"), "supply 1,000,000,000 TZV")
        self.assertEqual(finding.status, "same")

    def test_a_different_number_is_a_contradiction(self):
        finding = cc.compare(cc.read("supply is 500 TZV"), "supply is 1000 TZV")
        self.assertEqual(finding.status, "different")
        self.assertTrue(finding.is_conflict)
        self.assertIn("500", finding.reason)

    def test_one_states_and_the_other_denies(self):
        finding = cc.compare(cc.read("TZV is for sale"), "TZV is not for sale")
        self.assertEqual(finding.status, "different")
        self.assertIn("denies", finding.reason)

    def test_the_same_words_with_the_same_polarity(self):
        finding = cc.compare(cc.read("TZV is not for sale"), "TZV is not for sale")
        self.assertEqual(finding.status, "same")

    def test_nothing_in_common_is_unknown(self):
        finding = cc.compare(cc.read("banana is yellow"), "TZV supply is fixed")
        self.assertEqual(finding.status, "unknown")
        self.assertFalse(finding.is_conflict)

    def test_a_finding_carries_the_entry(self):
        finding = cc.compare(cc.read("supply is 500 TZV"), "supply 1000 TZV", title="Supply", entry_id="k1")
        self.assertEqual(finding.title, "Supply")
        self.assertEqual(finding.entry_id, "k1")
        self.assertIn("Supply", finding.line())

    def test_same_fact_helper(self):
        self.assertTrue(cc.same_fact("TZV supply is 1000000000", "supply is 1,000,000,000 TZV"))
        self.assertFalse(cc.same_fact("TZV supply is 500", "supply is 1000 TZV"))

    def test_contradicts_helper(self):
        self.assertTrue(cc.contradicts("TZV is for sale", "TZV is not for sale"))
        self.assertFalse(cc.contradicts("TZV is fixed", "TZV is fixed"))


class CheckTests(unittest.TestCase):
    def setUp(self):
        self.kb = FakeKB(
            [
                Entry("k1", "TZV supply", "TZV supply is 1000000000"),
                Entry("k2", "TZV sale", "TZV is not for sale"),
                Entry("k3", "Wallet shield", "shield warns about scam addresses"),
            ]
        )

    def test_a_fighting_statement_is_reported(self):
        findings = cc.check("TZV supply is 500", self.kb)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].entry_id, "k1")

    def test_a_matching_statement_finds_nothing(self):
        self.assertEqual(cc.check("TZV supply is 1000000000", self.kb), [])

    def test_a_denial_against_a_statement_is_reported(self):
        findings = cc.check("TZV is for sale", self.kb)
        self.assertTrue(any(f.entry_id == "k2" for f in findings))

    def test_a_question_is_not_checked(self):
        self.assertEqual(cc.check("What is TZV supply?", self.kb), [])

    def test_an_empty_statement_is_not_checked(self):
        self.assertEqual(cc.check("   ", self.kb), [])

    def test_an_unrelated_statement_finds_nothing(self):
        self.assertEqual(cc.check("banana is yellow", self.kb), [])

    def test_a_broken_store_is_not_a_contradiction(self):
        class Broken:
            def current(self):
                raise RuntimeError("gone")

        self.assertEqual(cc.check("TZV supply is 500", Broken()), [])

    def test_the_limit_stops_the_scan(self):
        entries = [Entry(f"k{i}", "TZV supply", f"TZV supply is {i}") for i in range(10)]
        findings = cc.check("TZV supply is 999", FakeKB(entries), limit=2)
        self.assertLessEqual(len(findings), 2)

    def test_verdict_with_nothing(self):
        self.assertEqual(cc.verdict([]), "no contradiction found")

    def test_verdict_with_one(self):
        findings = cc.check("TZV supply is 500", self.kb)
        self.assertIn("1 contradiction", cc.verdict(findings))

    def test_verdict_with_many(self):
        finding = cc.compare(cc.read("supply is 500"), "supply is 1000")
        self.assertIn("2 contradictions", cc.verdict([finding, finding]))

    def test_describe_lists_the_lines(self):
        findings = cc.check("TZV supply is 500", self.kb)
        text = cc.describe(findings)
        self.assertIn("1 contradiction", text)
        self.assertIn("TZV supply", text)


class SafeToAddTests(unittest.TestCase):
    def test_a_new_statement_is_safe(self):
        kb = FakeKB([Entry("k1", "TZV supply", "TZV supply is 1000000000")])
        result = cc.safe_to_add("Wallet shield warns about scam addresses", kb)
        self.assertTrue(result.safe)

    def test_a_fighting_statement_is_not_safe(self):
        kb = FakeKB([Entry("k1", "TZV supply", "TZV supply is 1000000000")])
        result = cc.safe_to_add("TZV supply is 500", kb)
        self.assertFalse(result.safe)
        self.assertIn("contradiction", result.line())

    def test_an_empty_store_makes_everything_safe(self):
        result = cc.safe_to_add("TZV supply is 500", FakeKB([]))
        self.assertTrue(result.safe)


class GuardTests(unittest.TestCase):
    def setUp(self):
        self.kb = FakeKB(
            [
                Entry("k1", "TZV supply", "TZV supply is 1000000000"),
                Entry("k2", "TZV sale", "TZV is not for sale"),
            ]
        )
        self.guard = cc.ConflictGuard(self.kb)

    def test_a_safe_statement_is_recorded_as_accepted(self):
        result = self.guard.check("Wallet shield warns about scam addresses")
        self.assertTrue(result.safe)
        self.assertEqual(len(self.guard.accepted), 1)
        self.assertEqual(self.guard.refused, [])

    def test_a_clashing_statement_is_recorded_as_refused(self):
        result = self.guard.check("TZV supply is 500")
        self.assertFalse(result.safe)
        self.assertEqual(len(self.guard.refused), 1)

    def test_summary_counts_both_kinds(self):
        self.guard.check("TZV supply is 500")
        self.guard.check("Wallet shield warns about scam addresses")
        summary = self.guard.summary()
        self.assertEqual(summary["checked"], 2)
        self.assertEqual(summary["accepted"], 1)
        self.assertEqual(summary["refused"], 1)

    def test_report_names_the_clashing_statement(self):
        self.guard.check("TZV supply is 500")
        text = self.guard.report()
        self.assertIn("0 safe", text)
        self.assertIn("1 clashing", text)
        self.assertIn("TZV supply is 500", text)

    def test_the_guard_never_writes_to_the_base(self):
        before = list(self.kb.current())
        self.guard.check("TZV supply is 500")
        self.assertEqual(list(self.kb.current()), before)

    def test_would_clash_reads_title_and_body_together(self):
        result = self.guard.would_clash("TZV supply", "is 500")
        self.assertFalse(result.safe)
        self.assertIn("TZV supply is 500", result.text)

    def test_the_limit_is_respected(self):
        guard = cc.ConflictGuard(self.kb, limit=1)
        guard.check("TZV supply is 500")
        self.assertEqual(guard.summary()["checked"], 1)

    def test_a_question_passes_the_guard(self):
        self.assertTrue(self.guard.check("What is the TZV supply?").safe)


class BatchTests(unittest.TestCase):
    def setUp(self):
        self.kb = FakeKB([Entry("k1", "TZV supply", "TZV supply is 1000000000")])

    def test_only_clashing_statements_are_returned(self):
        out = cc.check_many(["TZV supply is 500", "banana is yellow"], self.kb)
        self.assertEqual(list(out), ["TZV supply is 500"])

    def test_an_empty_list_gives_an_empty_dict(self):
        self.assertEqual(cc.check_many([], self.kb), {})

    def test_two_clashes_are_both_kept(self):
        out = cc.check_many(["TZV supply is 500", "TZV supply is 900"], self.kb)
        self.assertEqual(len(out), 2)

    def test_explain_a_clash(self):
        finding = cc.compare(cc.read("supply is 500"), "supply is 1000")
        text = cc.explain(finding)
        self.assertIn("fights with", text)
        self.assertIn("500", text)

    def test_explain_a_match(self):
        finding = cc.compare(cc.read("supply is 1000"), "supply is 1,000")
        self.assertIn("agrees with", cc.explain(finding))

    def test_explain_an_unknown(self):
        finding = cc.compare(cc.read("banana"), "supply is 1000")
        self.assertIn("says nothing about", cc.explain(finding))


class MoreNumberTests(unittest.TestCase):
    def test_a_number_with_rupees_and_commas(self):
        self.assertEqual(cc.numbers("₹1,25,000")[0][0], "125000")

    def test_a_unit_is_lower_cased(self):
        self.assertEqual(cc.numbers("250 TZV")[0][1], "tzv")

    def test_days_unit(self):
        self.assertEqual(cc.numbers("7 days")[0], ("7", "days"))

    def test_marathi_days_unit(self):
        self.assertEqual(cc.numbers("7 दिवस")[0], ("7", "दिवस"))

    def test_hindi_days_unit(self):
        self.assertEqual(cc.numbers("7 दिन")[0], ("7", "दिन"))

    def test_dollars_before_the_number(self):
        self.assertEqual(cc.numbers("$5")[0][1], "$")

    def test_two_numbers_one_with_a_unit(self):
        values = cc.numbers("from 10 to 20 tzv")
        self.assertEqual(values[0][0], "10")
        self.assertEqual(values[1], ("20", "tzv"))

    def test_a_number_at_the_end_of_the_text(self):
        self.assertEqual(cc.numbers("the answer is 42")[0], ("42", ""))

    def test_an_empty_text_has_no_numbers(self):
        self.assertEqual(cc.numbers(""), [])


class MorePolarityTests(unittest.TestCase):
    def test_does_not(self):
        self.assertTrue(cc.polarity("the wallet does not store keys"))

    def test_cannot(self):
        self.assertTrue(cc.polarity("the pin cannot be recovered"))

    def test_without(self):
        self.assertTrue(cc.polarity("the chain works without a server"))

    def test_marathi_nako(self):
        self.assertTrue(cc.polarity("हे करू नको"))

    def test_hindi_mat(self):
        self.assertTrue(cc.polarity("ऐसा मत करो"))

    def test_a_long_statement_without_a_denial(self):
        self.assertFalse(cc.polarity("the wallet keeps the keys on the phone with a pin"))

    def test_a_question_with_a_denial_is_still_negative(self):
        self.assertTrue(cc.polarity("is it not for sale?"))


class MoreCompareTests(unittest.TestCase):
    def test_one_shared_word_is_not_a_fight(self):
        finding = cc.compare(cc.read("TZV supply is 500"), "TZV is not for sale")
        self.assertNotEqual(finding.status, "different")

    def test_two_shared_words_with_opposite_polarity_is_a_fight(self):
        finding = cc.compare(cc.read("TZV is for sale"), "TZV is not for sale")
        self.assertEqual(finding.status, "different")

    def test_numbers_win_over_polarity(self):
        finding = cc.compare(cc.read("supply is not 500"), "supply is 1000")
        self.assertEqual(finding.status, "different")
        self.assertIn("500", finding.reason)

    def test_the_same_number_in_two_spellings(self):
        finding = cc.compare(cc.read("1,000,000,000 TZV"), "1000000000 tzv")
        self.assertEqual(finding.status, "same")

    def test_a_zero_is_a_number(self):
        finding = cc.compare(cc.read("the fee is 0"), "the fee is 5")
        self.assertEqual(finding.status, "different")

    def test_compare_with_an_empty_fact(self):
        finding = cc.compare(cc.read("TZV supply is 500"), "")
        self.assertEqual(finding.status, "unknown")


class MoreCheckTests(unittest.TestCase):
    def test_a_statement_with_a_unit_clashes_with_one_without(self):
        kb = FakeKB([Entry("k1", "Fee", "the fee is 5 tzv")])
        findings = cc.check("the fee is 9 tzv", kb)
        self.assertEqual(len(findings), 1)

    def test_a_denial_against_a_denial_is_not_a_clash(self):
        kb = FakeKB([Entry("k1", "Sale", "TZV is not for sale")])
        self.assertEqual(cc.check("TZV is not for sale", kb), [])

    def test_three_facts_checked_and_one_clashes(self):
        kb = FakeKB(
            [
                Entry("k1", "A", "TZV supply is 1000000000"),
                Entry("k2", "B", "TZV is not for sale"),
                Entry("k3", "C", "the wallet keeps keys on the phone"),
            ]
        )
        findings = cc.check("TZV supply is 42", kb)
        self.assertTrue(any(f.entry_id == "k1" for f in findings))
        self.assertFalse(any(f.entry_id == "k3" for f in findings))

    def test_the_finding_keeps_the_title_for_a_reader(self):
        kb = FakeKB([Entry("k1", "TZV supply", "TZV supply is 1000000000")])
        findings = cc.check("TZV supply is 42", kb)
        self.assertEqual(findings[0].title, "TZV supply")

    def test_a_marathi_clash_is_found(self):
        kb = FakeKB([Entry("k1", "पुरवठा", "TZV चा पुरवठा 1000000000 आहे")])
        findings = cc.check("TZV चा पुरवठा 500 आहे", kb)
        self.assertEqual(len(findings), 1)

    def test_a_hindi_clash_is_found(self):
        kb = FakeKB([Entry("k1", "सप्लाई", "TZV की सप्लाई 1000000000 है")])
        findings = cc.check("TZV की सप्लाई 500 है", kb)
        self.assertEqual(len(findings), 1)


class GuardMoreTests(unittest.TestCase):
    def setUp(self):
        self.kb = FakeKB([Entry("k1", "TZV supply", "TZV supply is 1000000000")])
        self.guard = cc.ConflictGuard(self.kb)

    def test_two_checks_are_both_in_the_log(self):
        self.guard.check("TZV supply is 42")
        self.guard.check("the wallet keeps keys on the phone")
        self.assertEqual(len(self.guard.log), 2)

    def test_a_second_clash_is_also_refused(self):
        self.guard.check("TZV supply is 42")
        self.guard.check("TZV supply is 43")
        self.assertEqual(len(self.guard.refused), 2)

    def test_the_report_of_a_clean_guard(self):
        self.guard.check("the wallet keeps keys on the phone")
        text = self.guard.report()
        self.assertIn("1 safe", text)
        self.assertIn("0 clashing", text)

    def test_a_broken_store_gives_a_safe_answer(self):
        class Broken:
            def current(self):
                raise RuntimeError("gone")

        guard = cc.ConflictGuard(Broken())
        self.assertTrue(guard.check("TZV supply is 42").safe)

    def test_would_clash_of_two_clean_parts(self):
        self.assertTrue(self.guard.would_clash("Wallet", "keeps keys on the phone").safe)

    def test_the_guard_keeps_the_order_of_the_log(self):
        self.guard.check("TZV supply is 42")
        self.guard.check("the wallet keeps keys on the phone")
        self.assertIn("42", self.guard.log[0].text)
        self.assertIn("wallet", self.guard.log[1].text)


class VerdictMoreTests(unittest.TestCase):
    def test_verdict_of_three_clashes(self):
        finding = cc.compare(cc.read("supply is 1"), "supply is 2")
        self.assertIn("3 contradictions", cc.verdict([finding] * 3))

    def test_describe_of_an_empty_list(self):
        self.assertEqual(cc.describe([]), "no contradiction found")

    def test_explain_of_a_same_finding(self):
        finding = cc.compare(cc.read("supply is 1000"), "supply is 1,000")
        self.assertIn("agrees", cc.explain(finding))

    def test_a_checked_line_of_a_safe_item(self):
        result = cc.safe_to_add("the wallet keeps keys on the phone", FakeKB([]))
        self.assertEqual(result.line(), "no contradiction found")


class StatementShapeTests(unittest.TestCase):
    def test_a_statement_with_no_number_has_no_value(self):
        self.assertEqual(cc.read("the wallet keeps keys on the phone").value, "")

    def test_the_first_number_is_the_value(self):
        self.assertEqual(cc.read("10 and 20 tzv").value, "10")

    def test_a_statement_is_frozen(self):
        statement = cc.read("TZV supply is 1000")
        with self.assertRaises(Exception):
            statement.text = "changed"

    def test_a_statement_keeps_every_number(self):
        statement = cc.read("from 10 to 20 tzv")
        self.assertEqual(len(statement.numbers), 2)

    def test_shared_words_are_case_folded(self):
        self.assertIn("tzv", cc.shared_words("TZV is fixed", "tzv supply"))

    def test_shared_words_ignore_punctuation(self):
        self.assertIn("supply", cc.shared_words("supply, is fixed", "the supply"))

    def test_shared_words_of_marathi_text(self):
        words = cc.shared_words("TZV चा पुरवठा मर्यादित आहे", "पुरवठा बदलत नाही")
        self.assertIn("पुरवठा", words)


if __name__ == "__main__":
    unittest.main()
