import unittest
from datetime import date

from studyloop.models import Topic


def make_topic(**overrides):
    data = {
        "title": "Binary Search Trees",
        "subject": "DSA",
        "created_on": "2026-12-10",
        "due_on": "2026-12-10",
    }
    data.update(overrides)
    return Topic(**data)


class TopicValidationTests(unittest.TestCase):
    def test_empty_title_rejected(self):
        with self.assertRaises(ValueError):
            make_topic(title="   ")

    def test_empty_subject_rejected(self):
        with self.assertRaises(ValueError):
            make_topic(subject="")

    def test_bad_created_date_rejected(self):
        with self.assertRaises(ValueError):
            make_topic(created_on="10-12-2026")

    def test_bad_exam_date_rejected(self):
        with self.assertRaises(ValueError):
            make_topic(exam_date="next week")

    def test_due_defaults_to_created_on(self):
        topic = Topic(title="OS", subject="Operating Systems", created_on="2026-12-01")
        self.assertEqual(topic.due_on, "2026-12-01")

    def test_ease_factor_clamped_on_construction(self):
        self.assertEqual(make_topic(ease_factor=99).ease_factor, 2.8)
        self.assertEqual(make_topic(ease_factor=0).ease_factor, 1.3)


class SchedulingTests(unittest.TestCase):
    def test_good_reviews_follow_sm2_intervals(self):
        topic = make_topic()
        day = date(2026, 12, 10)
        intervals = []
        for _ in range(4):
            topic.apply_review(4, day)
            intervals.append(topic.interval_days)
        # 1 day, then 6 days, then previous interval x ease (2.5), rounded.
        self.assertEqual(intervals, [1, 6, 15, 38])
        self.assertEqual(topic.repetition, 4)
        self.assertEqual(topic.reviews, 4)
        self.assertTrue(topic.is_mastered())

    def test_perfect_grade_raises_ease_factor(self):
        topic = make_topic()
        topic.apply_review(5, date(2026, 12, 10))
        self.assertGreater(topic.ease_factor, 2.5)

    def test_lapse_resets_repetition_and_counts(self):
        topic = make_topic()
        topic.apply_review(4, date(2026, 12, 10))
        topic.apply_review(4, date(2026, 12, 11))
        record = topic.apply_review(1, date(2026, 12, 17))
        self.assertEqual(topic.repetition, 0)
        self.assertEqual(topic.interval_days, 1)
        self.assertEqual(topic.lapses, 1)
        self.assertEqual(record["date"], "2026-12-17")
        self.assertEqual(topic.due_on, "2026-12-18")

    def test_ease_factor_never_drops_below_minimum(self):
        topic = make_topic()
        for offset in range(6):
            topic.apply_review(0, date(2026, 12, 10 + offset))
        self.assertEqual(topic.ease_factor, 1.3)

    def test_invalid_quality_rejected(self):
        topic = make_topic()
        for bad in (-1, 6, 4.0, "4", True, None):
            with self.assertRaises(ValueError):
                topic.apply_review(bad, date(2026, 12, 10))

    def test_history_records_each_review(self):
        topic = make_topic()
        topic.apply_review(3, date(2026, 12, 10))
        self.assertEqual(len(topic.history), 1)
        self.assertEqual(topic.history[0]["quality"], 3)


class PriorityTests(unittest.TestCase):
    def test_overdue_beats_due_today(self):
        on = date(2026, 12, 16)
        overdue = make_topic(title="A", due_on="2026-12-10")
        due_today = make_topic(title="B", due_on="2026-12-16")
        self.assertGreater(overdue.priority_score(on), due_today.priority_score(on))

    def test_near_exam_topic_comes_first(self):
        on = date(2026, 12, 16)
        soon = make_topic(title="Soon", due_on="2026-12-16", exam_date="2026-12-17")
        far = make_topic(title="Far", due_on="2026-12-16", exam_date="2027-03-01")
        self.assertGreater(soon.priority_score(on), far.priority_score(on))

    def test_tomorrows_exam_beats_exam_in_five_days(self):
        on = date(2026, 12, 16)
        tomorrow = make_topic(title="Tomorrow", due_on="2026-12-16", exam_date="2026-12-17")
        in_five = make_topic(title="InFive", due_on="2026-12-16", exam_date="2026-12-21")
        self.assertGreater(tomorrow.priority_score(on), in_five.priority_score(on))

    def test_exam_today_is_most_urgent(self):
        on = date(2026, 12, 16)
        today_exam = make_topic(title="Today", due_on="2026-12-16", exam_date="2026-12-16")
        tomorrow_exam = make_topic(title="Tomorrow", due_on="2026-12-16", exam_date="2026-12-17")
        self.assertGreater(today_exam.priority_score(on), tomorrow_exam.priority_score(on))


class SerialisationTests(unittest.TestCase):
    def test_round_trip(self):
        topic = make_topic(exam_date="2026-12-21")
        topic.apply_review(4, date(2026, 12, 10))
        clone = Topic.from_dict(topic.to_dict())
        self.assertEqual(clone.to_dict(), topic.to_dict())

    def test_unknown_fields_ignored(self):
        data = make_topic().to_dict()
        data["mystery"] = "ignored"
        self.assertEqual(Topic.from_dict(data).title, "Binary Search Trees")

    def test_non_dict_rejected(self):
        with self.assertRaises(ValueError):
            Topic.from_dict(["not", "a", "dict"])


if __name__ == "__main__":
    unittest.main()
