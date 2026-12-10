#!/usr/bin/env bash
# P1-CAL-NULL: the full release multi-pass search on all 256 READY-01 flipped records whose first pass
# reached SDE >= 12 (the other 64 of 320 stop at pass 1 and cannot pass). Together with those 64 this gives
# the exact full-search result for all 320 records (denominator 320). Claude Science endorsed this step (2026-12-10).
# Waits for the 32-record pilot, reuses its receipts (same code), then searches the rest. Main checkout only (OPS-09).
set -u
cd "$(dirname "$0")/.."
PILOT=docs/reports/P1-CAL-NULL/pilot32
OUT=docs/reports/P1-CAL-NULL/full256
mkdir -p "$OUT"
if [ -e "$OUT/DONE" ] || [ -e "$OUT/HALT.json" ]; then
  echo "Existing final marker. Refusing to restart or overwrite." >&2
  exit 1
fi
while [ ! -f "$PILOT/DONE" ]; do
  if [ -f "$PILOT/HALT.json" ]; then
    echo "Pilot halted. Full run not started." >&2
    exit 1
  fi
  sleep 30
done
cp -n "$PILOT"/*.json "$OUT"/ 2>/dev/null
export PYTHONPATH=. OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMBA_NUM_THREADS=1 PYTHONWARNINGS=ignore
PY=/home/juno/coldworlds/.ishoo/venv-pipe01/bin/python
xargs -P "${WORKERS:-16}" -I{} sh -c "[ -f $OUT/{}.json ] || $PY -m src.sde_calibration {} --full --out $OUT/{}.json > $OUT/{}.log 2>&1" \
  < docs/reports/P1-CAL-NULL/full256-targets.txt
worker_exit=$?
exec "$PY" -m src.null_completion "$OUT" "docs/reports/P1-CAL-NULL/full256-targets.txt" "$worker_exit"
