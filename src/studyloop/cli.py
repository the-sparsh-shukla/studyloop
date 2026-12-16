"""Command-line interface: `studyloop --db topics.json add ...`."""

from __future__ import annotations

import argparse
import os
import sys
from datetime import date
from pathlib import Path

from .models import Topic
from .planner import Planner
from .storage import StorageError

DEFAULT_DB = os.environ.get("STUDYLOOP_DB", "studyloop.json")


def _parse_day(value: str) -> date:
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"expected YYYY-MM-DD, got {value!r}") from exc


def _relative(topic: Topic, on: date) -> str:
    delta = (topic.due_date - on).days
    if delta < 0:
        return f"overdue by {-delta}d"
    if delta == 0:
        return "due today"
    if delta == 1:
        return "due tomorrow"
    return f"in {delta}d"


def _format_topic(topic: Topic, on: date) -> str:
    exam = f" · exam {topic.exam_date}" if topic.exam_date else ""
    rhythm = f"every {topic.interval_days}d" if topic.interval_days else "new"
    return (
        f"{topic.title} ({topic.subject}) — {_relative(topic, on)} "
        f"[{topic.due_on}] · rep {topic.repetition} · {rhythm}{exam}"
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="studyloop",
        description="Spaced-repetition study planner: add topics, see what is due, grade yourself.",
    )
    parser.add_argument("--db", default=DEFAULT_DB, help="store file (default: %(default)s)")
    parser.add_argument(
        "--today",
        type=_parse_day,
        default=None,
        metavar="YYYY-MM-DD",
        help="pretend today is this date (reproducible demos and tests)",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_add = sub.add_parser("add", help="add a topic (due immediately)")
    p_add.add_argument("title")
    p_add.add_argument("subject")
    p_add.add_argument("--exam", type=_parse_day, default=None, metavar="YYYY-MM-DD",
                       help="exam date for this topic, used for urgency")

    p_list = sub.add_parser("list", help="list topics")
    p_list.add_argument("--due", action="store_true", help="only topics due now")
    p_list.add_argument("--subject", default=None, help="only topics in this subject")

    sub.add_parser("due", help="what to revise now, most urgent first")

    p_done = sub.add_parser("done", help="record a review and reschedule the topic")
    p_done.add_argument("title")
    p_done.add_argument("--quality", type=int, choices=range(0, 6), default=4,
                        help="0 again · 1 hard · 2 ok · 3 good · 4 great · 5 easy (default: 4)")

    p_remove = sub.add_parser("remove", help="delete a topic")
    p_remove.add_argument("title")

    sub.add_parser("stats", help="totals, streak, and mastered count")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    planner = Planner(Path(args.db), today=args.today)
    on = planner.today()
    try:
        if args.command == "add":
            topic = planner.add(args.title, args.subject, exam_date=args.exam, on=on)
            print(f"added {_format_topic(topic, on)}")
        elif args.command == "list":
            if args.due:
                topics = planner.due(on)
            else:
                topics = planner.topics(subject=args.subject)
            if not topics:
                print("nothing here yet — add a topic first")
            for topic in topics:
                print(_format_topic(topic, on))
        elif args.command == "due":
            topics = planner.due(on)
            if not topics:
                print("all clear — nothing due")
            for topic in topics:
                print(_format_topic(topic, on))
        elif args.command == "done":
            topic = planner.complete(args.title, quality=args.quality, on=on)
            print(f"reviewed {topic.title}: next in {topic.interval_days}d on {topic.due_on}")
        elif args.command == "remove":
            topic = planner.remove(args.title)
            print(f"removed {topic.title}")
        elif args.command == "stats":
            stats = planner.stats(on)
            print(f"topics: {stats['total_topics']} across {len(stats['subjects'])} subject(s)")
            print(f"due now: {stats['due_now']} ({stats['overdue']} overdue)")
            print(f"mastered: {stats['mastered']}")
            print(f"reviews: {stats['total_reviews']} ({stats['total_lapses']} lapses)")
            print(f"streak: {stats['streak_days']} day(s)")
    except (ValueError, StorageError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
