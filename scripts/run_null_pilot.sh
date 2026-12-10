#!/usr/bin/env bash
# P1-CAL-NULL pilot: the full release multi-pass search on 32 flipped records drawn (seed 20261210)
# from the 256 READY-01 confirmation records whose first pass already reached SDE >= 12.
# These records were seen before (first pass only); this pilot measures the extra passes, not a fresh rate.
# Run from the main checkout only (OPS-09).
set -u
cd "$(dirname "$0")/.."
OUT=docs/reports/P1-CAL-NULL/pilot32
mkdir -p "$OUT"
if [ -e "$OUT/DONE" ] || [ -e "$OUT/HALT.json" ]; then
  echo "Existing final marker. Refusing to restart or overwrite." >&2
  exit 1
fi
export PYTHONPATH=. OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMBA_NUM_THREADS=1 PYTHONWARNINGS=ignore
PY=/home/juno/coldworlds/.ishoo/venv-pipe01/bin/python
xargs -P "${WORKERS:-16}" -I{} sh -c "[ -f $OUT/{}.json ] || $PY -m src.sde_calibration {} --full --out $OUT/{}.json > $OUT/{}.log 2>&1" \
  < docs/reports/P1-CAL-NULL/pilot32-targets.txt
worker_exit=$?
exec "$PY" -m src.null_completion "$OUT" "docs/reports/P1-CAL-NULL/pilot32-targets.txt" "$worker_exit"
