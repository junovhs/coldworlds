#!/usr/bin/env bash
# R3-W15: 463 CAL-V tune-half null curves (reflect / scramble) searched again with a 1.5 d wotan window
# (tier B, plan docs/runs/R3-W15.md, CAL-31). The window is the only change from CAL-V's null jobs.
# Waits for R1-W15's final marker (16-worker cap), 4-job smoke stage, then the queue. Main checkout only (OPS-09).
set -u
cd "$(dirname "$0")/.."
OUT=docs/reports/R3-W15/run
J=docs/reports/R3-W15/jobs.txt
W=docs/reports/R1-W15/run
while [ ! -e "$W/DONE" ] && [ ! -e "$W/HALT.json" ]; do sleep 60; done
mkdir -p "$OUT/reflect" "$OUT/scramble"
[ -e "$OUT/DONE" ] || [ -e "$OUT/HALT.json" ] && { echo "Final marker exists" >&2; exit 1; }
git rev-parse HEAD > "$OUT/git-sha.txt"
date -u +%FT%TZ > "$OUT/started.txt"
export PYTHONPATH=. OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMBA_NUM_THREADS=1 PYTHONWARNINGS=ignore
export COLDWORLDS_WOTAN_WINDOW=1.5
PY=/home/juno/coldworlds/.ishoo/venv-pipe01/bin/python
job() {
  [ -s "$OUT/$1/$2.json" ] || timeout 3600 "$PY" -X faulthandler -m src.calib_campaign "$1" "$2" \
    --out "$OUT/$1/$2.json" > "$OUT/$1/$2.log" 2>&1
}
export -f job; export OUT PY
head -4 "$J" | xargs -P 4 -L 1 bash -c 'job "$0" "$1"'
head -4 "$J" | while read -r k c; do
  [ -s "$OUT/$k/$c.json" ] || { echo "{\"reason\":\"smoke job $k $c failed\"}" > "$OUT/HALT.json"; exit 1; }
done
[ -e "$OUT/HALT.json" ] && exit 1
date -u +%FT%TZ > "$OUT/smoke-passed.txt"
xargs -P "${WORKERS:-16}" -L 1 bash -c 'job "$0" "$1"' < "$J"
worker_exit=$?
cp "$J" "$OUT/queue.txt"
exec "$PY" -m src.calv_completion "$OUT" "$OUT/queue.txt" "$worker_exit"
