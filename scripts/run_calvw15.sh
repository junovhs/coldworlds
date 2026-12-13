#!/usr/bin/env bash
# CALV-W15 (DEC-27 Gate B; plan docs/runs/CALV-W15.md): CAL-V's jobs searched again with a 1.5 d wotan window.
# R1-W15 (246 plain) and R3-W15 (463 tune-half nulls) receipts are reused; this runs the other 3,057 jobs in two
# sealed stages: STAGE=tune (1,244 jobs, smoke first) then, only after the Gate B1 verdict is written in the plan,
# STAGE=hold (1,813 jobs). Inject jobs replant CAL-V's frozen planet (--injection-from), so planets are paired.
# Main checkout only (OPS-09); 16 workers; jobs longest-first.
set -u
cd "$(dirname "$0")/.."
STAGE=${STAGE:?set STAGE=tune or STAGE=hold}
OUT=docs/reports/CALV-W15/$STAGE
J=docs/reports/CALV-W15/jobs-$STAGE.txt
[ -f "$J" ] || { echo "no job list $J" >&2; exit 1; }
if [ "$STAGE" = hold ] && ! grep -q "^B1 verdict: PASS" docs/runs/CALV-W15.md; then
  echo "refusing: stage hold needs an affirmative 'B1 verdict: PASS' line in docs/runs/CALV-W15.md (CW-CR-001 Q1)" >&2; exit 1
fi
mkdir -p "$OUT/reflect" "$OUT/scramble" "$OUT/inject" "$OUT/plain"
[ -e "$OUT/DONE" ] || [ -e "$OUT/HALT.json" ] && { echo "Final marker exists in $OUT" >&2; exit 1; }
git rev-parse HEAD > "$OUT/git-sha.txt"
date -u +%FT%TZ >> "$OUT/started.txt"
export PYTHONPATH=. OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMBA_NUM_THREADS=1 PYTHONWARNINGS=ignore
export COLDWORLDS_WOTAN_WINDOW=1.5
PY=/home/juno/coldworlds/.ishoo/venv-pipe01/bin/python
CALV=docs/reports/CAL-V/run
job() {
  local extra=()
  [ "$1" = inject ] && extra=(--injection-from "$CALV/inject/$2.json")
  [ -s "$OUT/$1/$2.json" ] || timeout 3600 "$PY" -X faulthandler -m src.calib_campaign "$1" "$2" \
    --out "$OUT/$1/$2.json" "${extra[@]}" > "$OUT/$1/$2.log" 2>&1
}
export -f job; export OUT PY CALV
if [ ! -e "$OUT/smoke-passed.txt" ]; then
  head -4 "$J" | xargs -P 4 -L 1 bash -c 'job "$0" "$1"'
  head -4 "$J" | while read -r k c; do
    [ -s "$OUT/$k/$c.json" ] || { echo "{\"reason\":\"smoke job $k $c failed\"}" > "$OUT/HALT.json"; exit 1; }
  done
  [ -e "$OUT/HALT.json" ] && exit 1
  date -u +%FT%TZ > "$OUT/smoke-passed.txt"
fi
xargs -P "${WORKERS:-16}" -L 1 bash -c 'job "$0" "$1"' < "$J"
worker_exit=$?
cp "$J" "$OUT/queue.txt"
exec "$PY" -m src.calv_completion "$OUT" "$OUT/queue.txt" "$worker_exit"
