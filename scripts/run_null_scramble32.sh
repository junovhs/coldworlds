#!/usr/bin/env bash
# CAL-04 pilot (captain, 2026-12-11): full release multi-pass search on the 32 frozen fresh stars
# (shards/P1-CAL-scramble-pilot-metadata.json, CAL-06) with the year-block scramble (CAL-05, DEC-15).
# Main checkout only (OPS-09). DONE only after src.null_completion verifies every receipt (OPS-12).
set -u
cd "$(dirname "$0")/.."
OUT=docs/reports/P1-CAL-NULL/scramble32
TARGETS=docs/reports/P1-CAL-NULL/scramble32-targets.txt
mkdir -p "$OUT"
if [ -e "$OUT/DONE" ] || [ -e "$OUT/HALT.json" ]; then
  echo "Existing final marker. Refusing to restart or overwrite." >&2; exit 1
fi
git rev-parse HEAD > "$OUT/git-sha.txt"
export PYTHONPATH=. OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMBA_NUM_THREADS=1 PYTHONWARNINGS=ignore
PY=/home/juno/coldworlds/.ishoo/venv-pipe01/bin/python
xargs -P "${WORKERS:-15}" -I{} sh -c "[ -f $OUT/{}.json ] || $PY -X faulthandler -m src.sde_calibration {} --full --transform scramble_years --out $OUT/{}.json > $OUT/{}.log 2>&1" < "$TARGETS"
worker_exit=$?
exec "$PY" -m src.null_completion "$OUT" "$TARGETS" "$worker_exit"
