"""Tests for learning_from_chats: what is offered, and what only a yes allows."""

import tempfile
import unittest
from dataclasses import dataclass, field
from pathlib import Path

import learning_from_chats as lc


@dataclass
class AddedEntry:
    title: str
    body: str
    source: str
    language: str
    origin: str
    id: str = "e1"


class FakeKB:
    """Stands in for KnowledgeBase: records what was added, nothing else."""

    def __init__(self):
        self.added: list[AddedEntry] = []
        self._next = 0

    def add(self, title, body, source="", language="mr", origin="person"):
        self._next += 1
        entry = AddedEntry(title, body, source, language, origin, id=f"e{self._next}")
        self.added.append(entry)
        return entry


def store_in(tmp: str) -> lc.PendingStore:
    return lc.PendingStore(Path(tmp) / "pending_facts.json")


class ExtractTests(unittest.TestCase):
    def test_remember_offers_one_candidate(self):
        found = lc.extract("Remember that the shop opens at nine.")
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].language, "en")
        self.assertIn("shop opens at nine", found[0].body)

    def test_remember_in_marathi(self):
        found = lc.extract("लक्षात ठेवा दुकान सकाळी नऊ वाजता उघडतं.")
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].language, "mr")

    def test_remember_in_hindi(self):
        found = lc.extract("याद रखो दुकान सुबह नौ बजे खुलती है।")
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].language, "hi")

    def test_my_name_english(self):
        found = lc.extract("My name is Dattu.")
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].title, "Name")
        self.assertEqual(found[0].body, "Dattu")

    def test_my_name_marathi(self):
        found = lc.extract("माझं नाव दत्तू आहे.")
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].title, "नाव")
        self.assertEqual(found[0].body, "दत्तू")

    def test_my_name_hindi(self):
        found = lc.extract("मेरा नाम दत्तू है")
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].title, "नाम")
        self.assertEqual(found[0].body, "दत्तू")

    def test_means_english(self):
        found = lc.extract("Khata means a small shop ledger.")
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].title, "Khata")
        self.assertIn("small shop ledger", found[0].body)

    def test_means_marathi(self):
        found = lc.extract("उधारी म्हणजे द्यायचे पैसे.")
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].title, "उधारी")

    def test_a_plain_question_offers_nothing(self):
        self.assertEqual(lc.extract("What is TZV?"), [])
        self.assertEqual(lc.extract("TZV काय आहे?"), [])

    def test_an_empty_message_offers_nothing(self):
        self.assertEqual(lc.extract(""), [])
        self.assertEqual(lc.extract("   "), [])

    def test_two_marked_sentences_give_two_candidates(self):
        found = lc.extract("Remember that the shop opens at nine. Remember that it closes at eight.")
        self.assertEqual(len(found), 2)

    def test_the_same_fact_twice_gives_one_candidate(self):
        found = lc.extract("Remember that the shop opens at nine. Remember that the shop opens at nine.")
        self.assertEqual(len(found), 1)

    def test_the_language_can_be_forced(self):
        found = lc.extract("Remember that the shop opens at nine.", language="mr")
        self.assertEqual(found[0].language, "mr")

    def test_a_very_long_fact_is_cut(self):
        found = lc.extract("Remember that " + "word " * 200)
        self.assertEqual(len(found), 1)
        self.assertLessEqual(len(found[0].body), lc.MAX_BODY)

    def test_a_short_title_is_the_first_words(self):
        found = lc.extract("Remember that the shop opens at nine and closes at eight every day")
        self.assertEqual(len(found), 1)
        self.assertLessEqual(len(found[0].title), lc.MAX_TITLE)

    def test_the_message_is_kept_on_the_candidate(self):
        found = lc.extract("My name is Dattu.")
        self.assertIn("My name is Dattu", found[0].message)


class LanguageTests(unittest.TestCase):
    def test_english(self):
        self.assertEqual(lc.language_of("remember this"), "en")

    def test_marathi(self):
        self.assertEqual(lc.language_of("माझं नाव दत्तू आहे"), "mr")

    def test_hindi(self):
        self.assertEqual(lc.language_of("मेरा नाम दत्तू है"), "hi")

    def test_source_line_follows_the_language(self):
        self.assertEqual(lc.source_line("mr"), "तुम्ही सांगितलं")
        self.assertEqual(lc.source_line("hi"), "आपने बताया")
        self.assertEqual(lc.source_line("en"), "you told me")

    def test_normalise_collapses_the_spaces(self):
        self.assertEqual(lc.normalise("  The  Shop "), "the shop")


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = store_in(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_a_new_store_is_empty(self):
        self.assertEqual(len(self.store), 0)
        self.assertEqual(self.store.counts()["pending"], 0)

    def test_adding_one_candidate_persists_it(self):
        self.store.add(lc.Candidate("Name", "Dattu", "en"))
        again = store_in(self.tmp.name)
        self.assertEqual(len(again), 1)
        self.assertEqual(again.all()[0].title, "Name")

    def test_the_same_candidate_is_not_stored_twice(self):
        first = self.store.add(lc.Candidate("Name", "Dattu", "en"))
        second = self.store.add(lc.Candidate("Name", "Dattu", "en"))
        self.assertEqual(first.id, second.id)
        self.assertEqual(len(self.store), 1)

    def test_two_different_candidates_are_both_stored(self):
        self.store.add(lc.Candidate("Name", "Dattu", "en"))
        self.store.add(lc.Candidate("Shop", "opens at nine", "en"))
        self.assertEqual(len(self.store), 2)

    def test_pending_approved_and_rejected_are_told_apart(self):
        item = self.store.add(lc.Candidate("Name", "Dattu", "en"))
        self.assertEqual(len(self.store.pending()), 1)
        self.store.set_status(item.id, "approved")
        self.assertEqual(len(self.store.pending()), 0)
        self.assertEqual(len(self.store.approved()), 1)
        self.store.set_status(item.id, "rejected", note="not true")
        self.assertEqual(len(self.store.rejected()), 1)
        self.assertEqual(self.store.get(item.id).note, "not true")

    def test_get_of_an_unknown_id_is_none(self):
        self.assertIsNone(self.store.get("nope"))

    def test_forget_removes_one_candidate(self):
        item = self.store.add(lc.Candidate("Name", "Dattu", "en"))
        self.assertTrue(self.store.forget(item.id))
        self.assertEqual(len(self.store), 0)
        self.assertFalse(self.store.forget(item.id))

    def test_counts_add_up(self):
        a = self.store.add(lc.Candidate("A", "one", "en"))
        b = self.store.add(lc.Candidate("B", "two", "en"))
        self.store.set_status(a.id, "approved")
        self.store.set_status(b.id, "rejected")
        counts = self.store.counts()
        self.assertEqual(counts, {"pending": 0, "approved": 1, "rejected": 1, "total": 2})

    def test_a_broken_file_raises_rather_than_guessing(self):
        path = Path(self.tmp.name) / "broken.json"
        path.write_text("{not json", encoding="utf-8")
        with self.assertRaises(Exception):
            lc.PendingStore(path)

    def test_an_empty_file_is_an_empty_list(self):
        path = Path(self.tmp.name) / "empty.json"
        path.write_text("[]", encoding="utf-8")
        self.assertEqual(len(lc.PendingStore(path)), 0)


class LearnerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = store_in(self.tmp.name)
        self.kb = FakeKB()
        self.learner = lc.Learner(self.store, self.kb)

    def tearDown(self):
        self.tmp.cleanup()

    def test_offer_stores_but_does_not_write_to_the_knowledge_base(self):
        self.learner.offer("Remember that the shop opens at nine.")
        self.assertEqual(len(self.store.pending()), 1)
        self.assertEqual(self.kb.added, [])

    def test_approve_writes_the_fact_with_its_source(self):
        offered = self.learner.offer("Remember that the shop opens at nine.")
        done = self.learner.approve(offered[0].id)
        self.assertTrue(done.is_approved)
        self.assertEqual(len(self.kb.added), 1)
        entry = self.kb.added[0]
        self.assertEqual(entry.origin, "person")
        self.assertEqual(entry.source, "you told me")
        self.assertIn("shop opens at nine", entry.body)

    def test_approve_keeps_the_marathi_source_line(self):
        offered = self.learner.offer("लक्षात ठेवा दुकान नऊ वाजता उघडतं.")
        self.learner.approve(offered[0].id)
        self.assertEqual(self.kb.added[0].source, "तुम्ही सांगितलं")
        self.assertEqual(self.kb.added[0].language, "mr")

    def test_approve_twice_adds_only_once(self):
        offered = self.learner.offer("Remember that the shop opens at nine.")
        self.learner.approve(offered[0].id)
        self.learner.approve(offered[0].id)
        self.assertEqual(len(self.kb.added), 1)

    def test_reject_keeps_it_out_of_the_knowledge_base(self):
        offered = self.learner.offer("Remember that the shop opens at nine.")
        self.learner.reject(offered[0].id, note="wrong")
        self.assertEqual(self.kb.added, [])
        self.assertEqual(len(self.store.rejected()), 1)

    def test_reject_then_approve_still_writes(self):
        offered = self.learner.offer("Remember that the shop opens at nine.")
        self.learner.reject(offered[0].id)
        self.learner.approve(offered[0].id)
        self.assertEqual(len(self.kb.added), 1)

    def test_approve_without_a_knowledge_base_is_refused(self):
        offered = self.learner.offer("Remember that the shop opens at nine.")
        bare = lc.Learner(self.store, None)
        with self.assertRaises(ValueError):
            bare.approve(offered[0].id)

    def test_approve_of_an_unknown_id_is_none(self):
        self.assertIsNone(self.learner.approve("nope"))

    def test_approve_all_writes_every_pending_candidate(self):
        self.learner.offer("Remember that the shop opens at nine. Remember that it closes at eight.")
        done = self.learner.approve_all()
        self.assertEqual(len(done), 2)
        self.assertEqual(len(self.kb.added), 2)
        self.assertEqual(self.learner.pending(), [])

    def test_summary_says_when_something_waits(self):
        self.learner.offer("Remember that the shop opens at nine.")
        summary = self.learner.summary()
        self.assertTrue(summary["waiting_for_a_yes"])
        self.assertEqual(summary["pending"], 1)

    def test_summary_of_an_empty_store(self):
        summary = self.learner.summary()
        self.assertFalse(summary["waiting_for_a_yes"])
        self.assertEqual(summary["total"], 0)

    def test_a_message_with_nothing_to_learn_offers_nothing(self):
        self.assertEqual(self.learner.offer("What is TZV?"), [])
        self.assertEqual(len(self.store), 0)

    def test_report_lists_the_candidates(self):
        self.learner.offer("Remember that the shop opens at nine.")
        text = lc.report(self.store)
        self.assertIn("[pending]", text)
        self.assertIn("pending 1", text)


class ConversationTests(unittest.TestCase):
    def test_two_messages_give_their_candidates(self):
        found = lc.extract_many(
            [
                "My name is Dattu.",
                "Remember that the shop opens at nine.",
            ]
        )
        self.assertEqual(len(found), 2)
        self.assertEqual(found[0].title, "Name")
        self.assertEqual(found[1].language, "en")

    def test_the_same_fact_in_two_messages_is_kept_once(self):
        found = lc.extract_many(
            [
                "Remember that the shop opens at nine.",
                "Remember that the shop opens at nine.",
            ]
        )
        self.assertEqual(len(found), 1)

    def test_an_empty_conversation_gives_nothing(self):
        self.assertEqual(lc.extract_many([]), [])
        self.assertEqual(lc.extract_many(["", "   "]), [])

    def test_offered_titles_lists_what_was_offered(self):
        titles = lc.offered_titles(["My name is Dattu.", "Remember that the shop opens at nine."])
        self.assertEqual(titles[0], "Name")
        self.assertEqual(len(titles), 2)

    def test_the_order_of_the_messages_is_kept(self):
        found = lc.extract_many(
            [
                "Remember that the shop opens at nine.",
                "My name is Dattu.",
            ]
        )
        self.assertIn("shop opens at nine", found[0].body)
        self.assertEqual(found[1].title, "Name")

    def test_a_message_with_nothing_to_learn_is_skipped(self):
        found = lc.extract_many(["What is TZV?", "My name is Dattu."])
        self.assertEqual(len(found), 1)

    def test_offer_many_stores_every_candidate_as_pending(self):
        tmp = tempfile.TemporaryDirectory()
        try:
            store = store_in(tmp.name)
            kb = FakeKB()
            learner = lc.Learner(store, kb)
            offered = learner.offer_many(
                [
                    "My name is Dattu.",
                    "Remember that the shop opens at nine.",
                ]
            )
            self.assertEqual(len(offered), 2)
            self.assertEqual(len(store.pending()), 2)
            self.assertEqual(kb.added, [])
        finally:
            tmp.cleanup()

    def test_offer_many_twice_does_not_duplicate(self):
        tmp = tempfile.TemporaryDirectory()
        try:
            store = store_in(tmp.name)
            learner = lc.Learner(store, FakeKB())
            messages = ["Remember that the shop opens at nine."]
            learner.offer_many(messages)
            learner.offer_many(messages)
            self.assertEqual(len(store), 1)
        finally:
            tmp.cleanup()

    def test_a_conversation_offered_and_approved_writes_each_fact_once(self):
        tmp = tempfile.TemporaryDirectory()
        try:
            store = store_in(tmp.name)
            kb = FakeKB()
            learner = lc.Learner(store, kb)
            learner.offer_many(
                [
                    "My name is Dattu.",
                    "Remember that the shop opens at nine.",
                    "What is TZV?",
                ]
            )
            learner.approve_all()
            self.assertEqual(len(kb.added), 2)
            self.assertEqual(len(store.pending()), 0)
        finally:
            tmp.cleanup()


class CandidateTests(unittest.TestCase):
    def test_the_id_is_stable_for_the_same_fact(self):
        first = lc.Candidate("Name", "Dattu", "en")
        second = lc.Candidate("Name", "Dattu", "en")
        self.assertEqual(first.id, second.id)

    def test_two_different_facts_get_different_ids(self):
        self.assertNotEqual(lc.Candidate("Name", "Dattu").id, lc.Candidate("Name", "Ramesh").id)

    def test_a_candidate_starts_pending(self):
        item = lc.Candidate("Name", "Dattu")
        self.assertTrue(item.is_pending)
        self.assertFalse(item.is_approved)

    def test_the_line_shows_the_status(self):
        item = lc.Candidate("Name", "Dattu", status="approved")
        self.assertIn("[approved]", item.line())

    def test_the_title_is_cut_to_the_limit(self):
        item = lc.Candidate("x" * 500, "body")
        self.assertLessEqual(len(item.title), lc.MAX_TITLE)

    def test_the_body_is_cut_to_the_limit(self):
        item = lc.Candidate("title", "y" * 1000)
        self.assertLessEqual(len(item.body), lc.MAX_BODY)

    def test_as_dict_round_trips_through_the_store(self):
        tmp = tempfile.TemporaryDirectory()
        try:
            store = store_in(tmp.name)
            item = lc.Candidate("Name", "Dattu", "en", "My name is Dattu.")
            store.add(item)
            again = store_in(tmp.name).all()[0]
            self.assertEqual(again.id, item.id)
            self.assertEqual(again.title, item.title)
            self.assertEqual(again.body, item.body)
            self.assertEqual(again.status, "pending")
        finally:
            tmp.cleanup()


class EdgeTests(unittest.TestCase):
    def test_remember_with_a_colon(self):
        found = lc.extract("Remember: the shop opens at nine")
        self.assertEqual(len(found), 1)
        self.assertIn("shop opens at nine", found[0].body)

    def test_note_that_is_accepted(self):
        found = lc.extract("Note that the shop opens at nine.")
        self.assertEqual(len(found), 1)

    def test_keep_in_mind_is_accepted(self):
        found = lc.extract("Keep in mind that the shop opens at nine.")
        self.assertEqual(len(found), 1)

    def test_remember_with_nothing_after_it_offers_nothing(self):
        self.assertEqual(lc.extract("Remember that."), [])

    def test_a_name_too_long_is_not_taken(self):
        self.assertEqual(lc.extract("My name is " + "x" * 90), [])

    def test_a_single_word_message_offers_nothing(self):
        self.assertEqual(lc.extract("ok"), [])
        self.assertEqual(lc.extract("हो"), [])

    def test_means_needs_both_sides(self):
        self.assertEqual(lc.extract("means"), [])
        self.assertEqual(lc.extract("Khata means"), [])

    def test_a_question_mark_does_not_stop_the_marker(self):
        found = lc.extract("Remember that the shop opens at nine?")
        self.assertEqual(len(found), 1)

    def test_the_store_file_is_created_only_when_something_is_added(self):
        tmp = tempfile.TemporaryDirectory()
        try:
            store = store_in(tmp.name)
            path = Path(tmp.name) / "pending_facts.json"
            self.assertFalse(path.exists())
            store.add(lc.Candidate("Name", "Dattu", "en"))
            self.assertTrue(path.exists())
        finally:
            tmp.cleanup()

    def test_a_dict_shaped_file_is_read(self):
        tmp = tempfile.TemporaryDirectory()
        try:
            path = Path(tmp.name) / "pending_facts.json"
            path.write_text('{"candidates": [{"title": "Name", "body": "Dattu", "language": "en"}]}', encoding="utf-8")
            store = lc.PendingStore(path)
            self.assertEqual(len(store), 1)
            self.assertEqual(store.all()[0].title, "Name")
        finally:
            tmp.cleanup()

    def test_a_row_that_is_not_a_dict_is_skipped(self):
        tmp = tempfile.TemporaryDirectory()
        try:
            path = Path(tmp.name) / "pending_facts.json"
            path.write_text('[{"title": "Name", "body": "Dattu"}, "junk"]', encoding="utf-8")
            store = lc.PendingStore(path)
            self.assertEqual(len(store), 1)
        finally:
            tmp.cleanup()

    def test_the_report_of_an_empty_store(self):
        tmp = tempfile.TemporaryDirectory()
        try:
            text = lc.report(store_in(tmp.name))
            self.assertIn("pending 0", text)
        finally:
            tmp.cleanup()

    def test_offer_keeps_the_marathi_language_on_the_candidate(self):
        tmp = tempfile.TemporaryDirectory()
        try:
            store = store_in(tmp.name)
            offered = lc.Learner(store, FakeKB()).offer("लक्षात ठेवा दुकान नऊ वाजता उघडतं.")
            self.assertEqual(offered[0].language, "mr")
        finally:
            tmp.cleanup()

    def test_a_candidate_survives_a_restart_of_the_store(self):
        tmp = tempfile.TemporaryDirectory()
        try:
            store = store_in(tmp.name)
            item = store.add(lc.Candidate("Name", "Dattu", "en"))
            store.set_status(item.id, "approved", entry_id="e9")
            again = store_in(tmp.name).get(item.id)
            self.assertEqual(again.status, "approved")
            self.assertEqual(again.entry_id, "e9")
        finally:
            tmp.cleanup()


if __name__ == "__main__":
    unittest.main()
