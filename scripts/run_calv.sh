#!/usr/bin/env bash
# CAL-V calibration campaign (captain, 2026-12-11; tier C, captain sign-off; plan docs/runs/CAL-V.md).
# Waits for the scramble500 run to finish (16-worker cap), runs an 8-job smoke stage, then the full queue.
# Main checkout only (OPS-09). Never overwrites a final marker. Each job is capped at 1 h.
set -u
cd "$(dirname "$0")/.."
OUT=docs/reports/CAL-V/run
Q=docs/reports/CAL-V/queue.txt
S=docs/reports/CAL-V/smoke.txt
WAIT=docs/reports/P1-CAL-NULL/scramble500-service
mkdir -p "$OUT"
[ -e "$OUT/DONE" ] || [ -e "$OUT/HALT.json" ] && { echo "Final marker exists" >&2; exit 1; }
while [ ! -e "$WAIT/DONE" ] && [ ! -e "$WAIT/HALT.json" ] && pgrep -f "sde_calibration .*scramble500" >/dev/null; do sleep 60; done
git rev-parse HEAD > "$OUT/git-sha.txt"
date -u +%FT%TZ > "$OUT/started.txt"
export PYTHONPATH=. OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMBA_NUM_THREADS=1 PYTHONWARNINGS=ignore
PY=/home/juno/coldworlds/.ishoo/venv-pipe01/bin/python
job() { mkdir -p "$OUT/$1"; [ -f "$OUT/$1/$2.json" ] || timeout 3600 "$PY" -X faulthandler -m src.calib_campaign "$1" "$2" --out "$OUT/$1/$2.json" > "$OUT/$1/$2.log" 2>&1; }
export -f job; export OUT PY
xargs -P 8 -L 1 bash -c 'job "$0" "$1"' < "$S"
for line in $(tr ' ' '/' < "$S"); do
  [ -s "$OUT/$line.json" ] || { echo "{\"reason\":\"smoke job $line failed\"}" > "$OUT/HALT.json"; exit 1; }
done
date -u +%FT%TZ > "$OUT/smoke-passed.txt"
xargs -P "${WORKERS:-16}" -L 1 bash -c 'job "$0" "$1"' < "$Q"
worker_exit=$?
exec "$PY" -m src.calv_completion "$OUT" "$Q" "$worker_exit"
