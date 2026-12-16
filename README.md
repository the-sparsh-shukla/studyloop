# StudyLoop

![CI](https://github.com/the-sparsh-shukla/studyloop/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)

A spaced-repetition study planner that lives in your terminal. Add the topics
you need to revise, grade yourself after each one, and StudyLoop works out
when to bring each topic back — with topics for near exams surfacing first.

No accounts, no sync, no dependencies. Everything is stored in one small
JSON file you own.

## Why

Revision usually fails in a boring way: you re-read everything on day one,
then nothing for a week, then panic the night before the exam. StudyLoop
flips that. Each topic comes back after 1 day, then 6 days, then on a longer
leash — and if an exam is close, that topic jumps the queue.

## Quickstart

```bash
git clone https://github.com/the-sparsh-shukla/studyloop.git
cd studyloop
python -m pip install -e .
studyloop add "Process Scheduling" "Operating Systems" --exam 2026-12-17
studyloop due
```

Python 3.10 or newer. There is nothing else to install.

## Demo

Real output from `examples/demo.sh` (fixed date, throwaway store):

```text
$ studyloop --db demo.json --today 2026-12-16 add "Process Scheduling" "Operating Systems" --exam 2026-12-17
added Process Scheduling (Operating Systems) — due today [2026-12-16] · rep 0 · new · exam 2026-12-17
$ studyloop --db demo.json --today 2026-12-16 add "Binary Search Trees" "DSA" --exam 2026-12-21
added Binary Search Trees (DSA) — due today [2026-12-16] · rep 0 · new · exam 2026-12-21
$ studyloop --db demo.json --today 2026-12-16 add "Normalisation" "DBMS" --exam 2027-01-10
added Normalisation (DBMS) — due today [2026-12-16] · rep 0 · new · exam 2027-01-10
$ studyloop --db demo.json --today 2026-12-16 due
Process Scheduling (Operating Systems) — due today [2026-12-16] · rep 0 · new · exam 2026-12-17
Binary Search Trees (DSA) — due today [2026-12-16] · rep 0 · new · exam 2026-12-21
Normalisation (DBMS) — due today [2026-12-16] · rep 0 · new · exam 2027-01-10
$ studyloop --db demo.json --today 2026-12-16 done "Process Scheduling" --quality 4
reviewed Process Scheduling: next in 1d on 2026-12-17
$ studyloop --db demo.json --today 2026-12-16 done "Binary Search Trees" --quality 5
reviewed Binary Search Trees: next in 1d on 2026-12-17
$ studyloop --db demo.json --today 2026-12-17 stats
topics: 3 across 3 subject(s)
due now: 3 (1 overdue)
mastered: 0
reviews: 2 (0 lapses)
streak: 1 day(s)
```

Notice the OS topic leads the queue: all three are due today, but its exam is
tomorrow, so it comes first.

## How scheduling works

StudyLoop uses the classic SM-2 spaced-repetition rules (SuperMemo),
simplified to whole days. After each review you grade yourself 0–5:

| Grade | Meaning | What happens |
|---|---|---|
| 0 | Again — total blank | Back tomorrow, counted as a lapse |
| 1 | Hard | Back tomorrow, counted as a lapse |
| 2 | Okay-ish | Back tomorrow, counted as a lapse |
| 3 | Good | Enters the interval ladder |
| 4 | Great | Enters the ladder, ease unchanged |
| 5 | Easy | Enters the ladder, ease increases |

Successful reviews follow the ladder **1 day → 6 days → previous interval ×
ease factor**. The ease factor starts at 2.5, moves with every grade, and is
clamped between 1.3 and 2.8 — so topics you keep finding hard come back
sooner, and topics you always ace stretch out. A topic counts as mastered
after four successful reviews with an interval of 30+ days.

On top of that, `due` sorts by an exam-aware priority score: overdue days
dominate, and a closer exam date adds urgency on top.

## Commands

| Command | What it does |
|---|---|
| `studyloop add <title> <subject> [--exam YYYY-MM-DD]` | Add a topic, due immediately |
| `studyloop list [--due] [--subject NAME]` | List topics, soonest first |
| `studyloop due` | What to revise now, most urgent first |
| `studyloop done <title> [--quality 0-5]` | Record a review and reschedule (default quality 4) |
| `studyloop remove <title>` | Delete a topic |
| `studyloop stats` | Totals, mastered count, lapses, streak |

Two global options, usable before the subcommand:

- `--db PATH` — store file to use (default `studyloop.json`, or `$STUDYLOOP_DB`)
- `--today YYYY-MM-DD` — pretend today is this date. Handy for demos and tests,
  and it makes every run reproducible.

## Library use

```python
from studyloop import Planner

planner = Planner("studyloop.json")          # zero dependencies, local JSON
planner.add("Deadlocks", "Operating Systems", exam_date="2026-12-17")

for topic in planner.due():
    print(topic.title, topic.due_on)

planner.complete("Deadlocks", quality=4)     # schedules the next review
print(planner.stats())                       # totals, streak, mastered count
```

See `examples/quickstart.py` for a runnable version.

## Your data

One file, `studyloop.json`, written atomically (a half-finished save can
never corrupt it). No network calls, no accounts, nothing leaves your
machine. Delete the file and StudyLoop starts fresh.

## Development

```bash
python -m pip install -e .
python -m unittest discover -s tests -v    # 38 tests
```

CI runs the suite on Python 3.10–3.13 and smoke-tests the CLI. [CONTRIBUTING.md](CONTRIBUTING.md)
has the ground rules — the short version is: standard library only, add a
test for every behaviour change, keep dates deterministic via `--today`.

Planned next steps are tracked in [CHANGELOG.md](CHANGELOG.md) and the
issue tracker. Ideas on the list: `--json` output for scripting, importing
topics from a CSV, and a weekly plan view.

## License

[MIT](LICENSE) — built by [Sparsh Shukla](https://github.com/the-sparsh-shukla),
a B.Tech CSE student who kept forgetting to revise Operating Systems.
