#!/usr/bin/env bash
# CAL-25 evaluation-only false-positive batch (tier B, plan docs/runs/CAL-FP.md). Same job code as CAL-V's plain kind.
# Starts only after CAL-V is sealed (16-worker cap). 4-job smoke stage, then the queue. Main checkout only (OPS-09).
set -u
cd "$(dirname "$0")/.."
OUT=docs/reports/CAL-V/fp-run
Q=docs/reports/CAL-V/fp-batch-queue.txt
S=docs/reports/CAL-V/fp-batch-smoke.txt
mkdir -p "$OUT"
[ -e "$OUT/DONE" ] || [ -e "$OUT/HALT.json" ] && { echo "Final marker exists" >&2; exit 1; }
[ -e docs/reports/CAL-V/run/DONE ] || { echo "CAL-V not sealed yet" >&2; exit 1; }
git rev-parse HEAD > "$OUT/git-sha.txt"
date -u +%FT%TZ > "$OUT/started.txt"
export PYTHONPATH=. OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMBA_NUM_THREADS=1 PYTHONWARNINGS=ignore
PY=/home/juno/coldworlds/.ishoo/venv-pipe01/bin/python
job() { mkdir -p "$OUT/$1"; [ -s "$OUT/$1/$2.json" ] || timeout 3600 "$PY" -X faulthandler -m src.calib_campaign "$1" "$2" --out "$OUT/$1/$2.json" > "$OUT/$1/$2.log" 2>&1; }
export -f job; export OUT PY
xargs -P 4 -L 1 bash -c 'job "$0" "$1"' < "$S"
for line in $(tr ' ' '/' < "$S"); do
  [ -s "$OUT/$line.json" ] || { echo "{\"reason\":\"smoke job $line failed\"}" > "$OUT/HALT.json"; exit 1; }
done
date -u +%FT%TZ > "$OUT/smoke-passed.txt"
xargs -P "${WORKERS:-16}" -L 1 bash -c 'job "$0" "$1"' < "$Q"
worker_exit=$?
exec "$PY" -m src.calv_completion "$OUT" "$Q" "$worker_exit"
