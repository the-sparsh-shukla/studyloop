#!/usr/bin/env bash
# Reproducible CLI tour. Uses a throwaway store and a fixed "today".
set -euo pipefail
DB="$(mktemp -t studyloop-demo.XXXXXX.json)"
trap 'rm -f "$DB"' EXIT

run() { echo "+ $*"; studyloop --db "$DB" --today 2026-12-16 "$@"; echo; }

run add "Process Scheduling" "Operating Systems" --exam 2026-12-17
run add "Binary Search Trees" "DSA" --exam 2026-12-21
run add "Normalisation" "DBMS" --exam 2027-01-10
run due
run done "Process Scheduling" --quality 4
run done "Binary Search Trees" --quality 5
run stats
