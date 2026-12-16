# Changelog

All notable changes to StudyLoop are recorded here, newest first.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

## [0.1.0] - 2026-12-16

First public release.

### Added

- `Topic` model with SM-2-style scheduling: 1 day, then 6 days, then
  previous interval × ease factor, with lapse reset and ease clamping.
- Exam-aware priority scoring, so near-exam topics surface first.
- `Planner` library API: add, list, due, complete, remove, upcoming, stats.
- Atomic JSON storage (`JsonStore`) with clear errors on corrupt files.
- CLI with `add`, `list`, `due`, `done`, `remove`, and `stats` subcommands,
  plus `--db` and `--today` options.
- Unit tests for the model, planner, storage, and CLI.
