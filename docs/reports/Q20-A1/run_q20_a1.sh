#!/usr/bin/env bash
# CW-CR-013 Stage A1 turnkey launcher for Homebox.
# Strictly enforces every pre-launch prerequisite before opening any target FITS:
#   1. Freeze SHA-256 verification
#   2. No overlapping search/vetting job
#   3. pytest tests/test_phase0.py tests/test_q20_a1.py
#   4. Live feed publication via `python3 -m src.live_feed publish`
# If ANY prerequisite fails, exits immediately without accessing target FITS.
set -euo pipefail

FREEZE="${1:-docs/reports/Q20-A1/freeze-v1.json}"
OUT="${2:-docs/reports/Q20-A1/results}"
PY="${PY:-python3}"

echo "[Q20-A1] Verifying freeze SHA-256: $FREEZE"
"$PY" -m src.q20_a1 verify-freeze "$FREEZE"

echo "[Q20-A1] Checking for overlapping ColdWorlds jobs..."
if pgrep -f "src\.(shard_run|calib_campaign|q20_a1)" >/dev/null 2>&1; then
  echo "ERROR: overlapping ColdWorlds job detected; aborting per CW-CR-013 §2." >&2
  exit 2
fi

echo "[Q20-A1] Running pre-launch test suite..."
"$PY" -m pytest tests/test_phase0.py tests/test_q20_a1.py -q

echo "[Q20-A1] Publishing live feed (required pre-launch gate)..."
"$PY" -m src.live_feed publish

echo "[Q20-A1] All CW-CR-013 §2 prerequisites verified. Launching Stage A1 (30-min cap, 1 worker)..."
"$PY" -m src.q20_a1 run "$FREEZE" --out "$OUT"
