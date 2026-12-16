import tempfile
import unittest
from datetime import date
from pathlib import Path

from studyloop.planner import Planner
from studyloop.storage import JsonStore, StorageError


class PlannerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "nested" / "studyloop.json"
        self.planner = Planner(self.db, today=date(2026, 12, 16))

    def tearDown(self):
        self.tmp.cleanup()

    def test_add_makes_topic_due_immediately(self):
        topic = self.planner.add("Process Scheduling", "Operating Systems",
                                 exam_date="2026-12-17")
        self.assertEqual(topic.due_on, "2026-12-16")
        self.assertTrue(topic.is_due(date(2026, 12, 16)))
        self.assertEqual(len(self.planner.topics()), 1)

    def test_add_duplicate_title_rejected_case_insensitively(self):
        self.planner.add("Deadlocks", "Operating Systems")
        with self.assertRaises(ValueError):
            self.planner.add("deadlocks", "Operating Systems")

    def test_complete_reschedules_topic(self):
        self.planner.add("Paging", "Operating Systems")
        topic = self.planner.complete("paging", quality=4, on=date(2026, 12, 16))
        self.assertEqual(topic.interval_days, 1)
        self.assertEqual(topic.due_on, "2026-12-17")
        self.assertEqual(self.planner.due(on=date(2026, 12, 16)), [])

    def test_complete_unknown_topic_rejected(self):
        with self.assertRaises(ValueError):
            self.planner.complete("Nope")

    def test_remove_topic(self):
        self.planner.add("Queues", "DSA")
        removed = self.planner.remove("Queues")
        self.assertEqual(removed.title, "Queues")
        self.assertEqual(self.planner.topics(), [])

    def test_due_orders_near_exam_first(self):
        self.planner.add("Far Exam Topic", "DSA", exam_date="2027-02-01")
        self.planner.add("Near Exam Topic", "DSA", exam_date="2026-12-17")
        due = self.planner.due(on=date(2026, 12, 16))
        self.assertEqual(due[0].title, "Near Exam Topic")

    def test_subject_filter_is_case_insensitive(self):
        self.planner.add("Graphs", "DSA")
        self.planner.add("Threads", "Operating Systems")
        subjects = [t.title for t in self.planner.topics(subject="dsa")]
        self.assertEqual(subjects, ["Graphs"])

    def test_upcoming_window(self):
        self.planner.add("Paging", "Operating Systems")
        self.planner.complete("Paging", quality=4, on=date(2026, 12, 16))  # due 17th
        self.planner.add("Now", "DSA")  # due today, not "upcoming"
        upcoming = self.planner.upcoming(days=7, on=date(2026, 12, 16))
        self.assertEqual([t.title for t in upcoming], ["Paging"])

    def test_stats_and_streak(self):
        self.planner.add("Paging", "Operating Systems")
        self.planner.add("Graphs", "DSA")
        self.planner.complete("Paging", quality=4, on=date(2026, 12, 14))
        self.planner.complete("Graphs", quality=4, on=date(2026, 12, 15))
        self.planner.complete("Paging", quality=4, on=date(2026, 12, 16))
        stats = self.planner.stats(on=date(2026, 12, 16))
        self.assertEqual(stats["total_topics"], 2)
        self.assertEqual(stats["subjects"], ["DSA", "Operating Systems"])
        self.assertEqual(stats["total_reviews"], 3)
        self.assertEqual(stats["streak_days"], 3)


class StorageTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "studyloop.json"
        self.store = JsonStore(self.db)

    def tearDown(self):
        self.tmp.cleanup()

    def test_missing_file_loads_empty(self):
        self.assertEqual(self.store.load(), [])

    def test_empty_file_loads_empty(self):
        self.db.write_text("", encoding="utf-8")
        self.assertEqual(self.store.load(), [])

    def test_round_trip_and_no_temp_file_left(self):
        planner = Planner(self.db, today=date(2026, 12, 16))
        planner.add("Deadlocks", "Operating Systems", exam_date="2026-12-17")
        loaded = self.store.load()
        self.assertEqual([t.title for t in loaded], ["Deadlocks"])
        self.assertEqual(loaded[0].exam_date, "2026-12-17")
        self.assertFalse(self.db.with_suffix(".json.tmp").exists())

    def test_corrupt_store_rejected(self):
        self.db.write_text("{not json", encoding="utf-8")
        with self.assertRaises(StorageError):
            self.store.load()

    def test_unrecognised_store_rejected(self):
        self.db.write_text('{"topics": "nope"}', encoding="utf-8")
        with self.assertRaises(StorageError):
            self.store.load()


if __name__ == "__main__":
    unittest.main()
