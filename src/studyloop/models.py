"""Core scheduling model for StudyLoop.

The scheduler follows the classic SM-2 spaced-repetition rules
(Piotr Wozniak, SuperMemo), simplified to whole days:

* first successful review  -> repeat after 1 day
* second successful review -> repeat after 6 days
* later reviews            -> previous interval x ease factor
* a review graded below "good" (quality < 3) resets the repetition
  counter, so the topic is seen again the next day
* the ease factor moves with every grade and is clamped to
  [1.3, 2.8], so hard topics naturally come back sooner
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import date, timedelta

MIN_EASE_FACTOR = 1.3
MAX_EASE_FACTOR = 2.8
INITIAL_EASE_FACTOR = 2.5


def _parse_date(value: str | None, field_name: str) -> date | None:
    if value is None:
        return None
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field_name} must be a YYYY-MM-DD date, got {value!r}") from exc


@dataclass
class Topic:
    """One thing to revise: a topic inside a subject."""

    title: str
    subject: str
    created_on: str
    exam_date: str | None = None
    due_on: str | None = None
    repetition: int = 0
    ease_factor: float = INITIAL_EASE_FACTOR
    interval_days: int = 0
    reviews: int = 0
    lapses: int = 0
    history: list[dict] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.title = str(self.title).strip()
        self.subject = str(self.subject).strip()
        if not self.title:
            raise ValueError("topic title must not be empty")
        if not self.subject:
            raise ValueError("subject must not be empty")
        _parse_date(self.created_on, "created_on")
        _parse_date(self.exam_date, "exam_date")
        _parse_date(self.due_on, "due_on")
        if self.due_on is None:
            self.due_on = self.created_on
        self.ease_factor = min(MAX_EASE_FACTOR, max(MIN_EASE_FACTOR, float(self.ease_factor)))

    # -- date helpers -----------------------------------------------------
    @property
    def due_date(self) -> date:
        parsed = _parse_date(self.due_on, "due_on")
        assert parsed is not None  # __post_init__ guarantees a value
        return parsed

    @property
    def exam(self) -> date | None:
        return _parse_date(self.exam_date, "exam_date")

    def days_overdue(self, on: date) -> int:
        return max(0, (on - self.due_date).days)

    def is_due(self, on: date) -> bool:
        return self.due_date <= on

    def is_mastered(self) -> bool:
        """Four successful reviews and a month-long interval: it has stuck."""
        return self.repetition >= 4 and self.interval_days >= 30

    def priority_score(self, on: date) -> float:
        """Higher means 'revise this first today'.

        Overdue days dominate; a near exam date adds urgency on top, so a
        topic for tomorrow's exam beats an equally overdue topic whose
        exam is a month away.
        """
        score = float(self.days_overdue(on) * 10)
        if self.due_date == on:
            score += 5
        exam = self.exam
        if exam is not None:
            days_left = (exam - on).days
            if days_left < 0:
                score += 40  # exam already passed; still finish the topic
            elif days_left == 0:
                score += 80
            elif days_left <= 30:
                # Slides from 44 (exam tomorrow) down to 15 (exam in a month),
                # so the nearer exam always wins an otherwise equal tie.
                score += 45 - days_left
        if self.repetition == 0:
            score += 1  # never reviewed: worth surfacing today
        return score

    # -- scheduling -------------------------------------------------------
    def apply_review(self, quality: int, on: date) -> dict:
        """Record a review graded 0 (again) .. 5 (easy) and reschedule."""
        if not isinstance(quality, int) or isinstance(quality, bool) or not 0 <= quality <= 5:
            raise ValueError(f"quality must be an integer from 0 to 5, got {quality!r}")

        old_ease = self.ease_factor
        if quality < 3:
            self.repetition = 0
            self.interval_days = 1
            self.lapses += 1
        else:
            if self.repetition == 0:
                self.interval_days = 1
            elif self.repetition == 1:
                self.interval_days = 6
            else:
                self.interval_days = max(1, round(self.interval_days * old_ease))
            self.repetition += 1

        # SM-2 ease update, clamped so intervals stay sane.
        self.ease_factor = min(
            MAX_EASE_FACTOR,
            max(MIN_EASE_FACTOR, old_ease + (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02))),
        )

        self.due_on = (on + timedelta(days=self.interval_days)).isoformat()
        self.reviews += 1
        record = {
            "date": on.isoformat(),
            "quality": quality,
            "interval_days": self.interval_days,
            "ease_factor": round(self.ease_factor, 3),
        }
        self.history.append(record)
        return record

    # -- serialisation ----------------------------------------------------
    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Topic":
        if not isinstance(data, dict):
            raise ValueError(f"topic record must be an object, got {type(data).__name__}")
        known = {
            "title", "subject", "created_on", "exam_date", "due_on",
            "repetition", "ease_factor", "interval_days", "reviews",
            "lapses", "history",
        }
        return cls(**{key: value for key, value in data.items() if key in known})
