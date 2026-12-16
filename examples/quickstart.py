"""Library quickstart: schedule a week of revision in a few lines.

Run from the repo root after `pip install -e .`:

    python examples/quickstart.py
"""

from datetime import date, timedelta

from studyloop import Planner

planner = Planner("studyloop.json", today=date(2026, 12, 16))
planner.add("Process Scheduling", "Operating Systems", exam_date="2026-12-17")
planner.add("Binary Search Trees", "DSA", exam_date="2026-12-21")
planner.add("Normalisation", "DBMS", exam_date="2027-01-10")

print("Due today, most urgent first:")
for topic in planner.due():
    print(f"  {topic.title} ({topic.subject})")

reviewed = planner.complete("Process Scheduling", quality=4)
print(f"\nReviewed {reviewed.title}: next in {reviewed.interval_days} day(s) on {reviewed.due_on}")

print("\nComing up this week:", [t.title for t in planner.upcoming(days=7)])
print("Stats:", planner.stats())
