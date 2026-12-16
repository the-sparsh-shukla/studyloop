"""Planner: add topics, find what is due, grade reviews, summarise."""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

from .models import Topic
from .storage import JsonStore


class Planner:
    def __init__(self, db_path: str | Path, today: date | None = None):
        self.store = JsonStore(db_path)
        self._today_override = today

    def today(self) -> date:
        return self._today_override or date.today()

    # -- topics -----------------------------------------------------------
    def add(
        self,
        title: str,
        subject: str,
        exam_date: date | str | None = None,
        on: date | None = None,
    ) -> Topic:
        on = on or self.today()
        exam_iso = None
        if isinstance(exam_date, date):
            exam_iso = exam_date.isoformat()
        elif exam_date:
            exam_iso = str(exam_date)
        topic = Topic(
            title=title,
            subject=subject,
            created_on=on.isoformat(),
            exam_date=exam_iso,
            due_on=on.isoformat(),  # due straight away: first review today
        )
        topics = self.store.load()
        if any(existing.title.casefold() == topic.title.casefold() for existing in topics):
            raise ValueError(f"a topic titled {topic.title!r} already exists")
        topics.append(topic)
        self.store.save(topics)
        return topic

    def topics(self, subject: str | None = None) -> list[Topic]:
        topics = self.store.load()
        if subject:
            topics = [t for t in topics if t.subject.casefold() == subject.strip().casefold()]
        return sorted(topics, key=lambda t: (t.due_date, t.title.casefold()))

    def _find(self, topics: list[Topic], title: str) -> Topic:
        needle = title.strip().casefold()
        for topic in topics:
            if topic.title.casefold() == needle:
                return topic
        raise ValueError(f"no topic titled {title!r} — try `studyloop list`")

    def complete(self, title: str, quality: int = 4, on: date | None = None) -> Topic:
        on = on or self.today()
        topics = self.store.load()
        topic = self._find(topics, title)
        topic.apply_review(quality, on)
        self.store.save(topics)
        return topic

    def remove(self, title: str) -> Topic:
        topics = self.store.load()
        topic = self._find(topics, title)
        topics.remove(topic)
        self.store.save(topics)
        return topic

    # -- views ------------------------------------------------------------
    def due(self, on: date | None = None) -> list[Topic]:
        on = on or self.today()
        waiting = [t for t in self.store.load() if t.is_due(on)]
        return sorted(waiting, key=lambda t: (-t.priority_score(on), t.due_date, t.title.casefold()))

    def upcoming(self, days: int = 7, on: date | None = None) -> list[Topic]:
        on = on or self.today()
        horizon = on + timedelta(days=days)
        soon = [t for t in self.store.load() if on < t.due_date <= horizon]
        return sorted(soon, key=lambda t: (t.due_date, t.title.casefold()))

    def stats(self, on: date | None = None) -> dict:
        on = on or self.today()
        topics = self.store.load()
        review_dates = {
            date.fromisoformat(entry["date"])
            for topic in topics
            for entry in topic.history
            if "date" in entry
        }
        return {
            "total_topics": len(topics),
            "subjects": sorted({t.subject for t in topics}),
            "due_now": sum(1 for t in topics if t.is_due(on)),
            "overdue": sum(1 for t in topics if t.days_overdue(on) > 0),
            "mastered": sum(1 for t in topics if t.is_mastered()),
            "total_reviews": sum(t.reviews for t in topics),
            "total_lapses": sum(t.lapses for t in topics),
            "streak_days": self._streak(review_dates, on),
        }

    @staticmethod
    def _streak(review_dates: set[date], on: date) -> int:
        cursor = on if on in review_dates else on - timedelta(days=1)
        streak = 0
        while cursor in review_dates:
            streak += 1
            cursor -= timedelta(days=1)
        return streak
