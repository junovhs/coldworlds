#!/usr/bin/env bash
# R1-W15: CAL-V's 246 known-planet hosts searched again, unmasked, with a 1.5 d wotan window instead of v1's 3.0 d
# (tier B, plan docs/runs/R1-W15.md, CAL-26). The window is the only change from CAL-V's plain jobs.
# 4-job smoke stage, then the queue. Main checkout only (OPS-09). Needs bench attempt 6 logged first.
set -u
cd "$(dirname "$0")/.."
OUT=docs/reports/R1-W15/run
J=docs/reports/R1-W15/jobs.txt
mkdir -p "$OUT/plain"
[ -e "$OUT/DONE" ] || [ -e "$OUT/HALT.json" ] && { echo "Final marker exists" >&2; exit 1; }
grep -q "^| 6 " docs/reports/P1-CTRL-01/attempts.md || { echo "Bench attempt 6 not logged" >&2; exit 1; }
git rev-parse HEAD > "$OUT/git-sha.txt"
date -u +%FT%TZ > "$OUT/started.txt"
export PYTHONPATH=. OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMBA_NUM_THREADS=1 PYTHONWARNINGS=ignore
export COLDWORLDS_WOTAN_WINDOW=1.5
PY=/home/juno/coldworlds/.ishoo/venv-pipe01/bin/python
job() {
  [ -s "$OUT/plain/$1.json" ] || timeout 3600 "$PY" -X faulthandler -m src.calib_campaign plain "$1" \
    --out "$OUT/plain/$1.json" > "$OUT/plain/$1.log" 2>&1
}
export -f job; export OUT PY
head -4 "$J" | xargs -P 4 -I{} bash -c 'job {}'
for kic in $(head -4 "$J"); do
  [ -s "$OUT/plain/$kic.json" ] || { echo "{\"reason\":\"smoke job $kic failed\"}" > "$OUT/HALT.json"; exit 1; }
done
date -u +%FT%TZ > "$OUT/smoke-passed.txt"
xargs -P "${WORKERS:-16}" -I{} bash -c 'job {}' < "$J"
worker_exit=$?
sed 's/^/plain /' "$J" > "$OUT/queue.txt"
exec "$PY" -m src.calv_completion "$OUT" "$OUT/queue.txt" "$worker_exit"
