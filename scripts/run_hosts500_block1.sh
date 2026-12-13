#!/usr/bin/env bash
# HOSTS-500 Block 1 (50 monitored hosts + 5 frozen embedded controls; CW-EO-001 §4.4, CW-CR-005).
# Main checkout only (OPS-09); 16 workers; 1 thread/worker; frozen v1 (3.0 d) in ~/.cache/coldworlds/r6-venv.
set -u
cd "$(dirname "$0")/.."
OUT=docs/reports/HOSTS-500/block-1
J=docs/reports/HOSTS-500/jobs-block-1.txt
FREEZE=docs/orders/PIPELINE-FREEZE-V1.json
PY=/home/juno/.cache/coldworlds/r6-venv/bin/python

[ -f "$J" ] || { echo "missing job list $J" >&2; exit 1; }
[ -x "$PY" ] || { echo "missing frozen venv $PY" >&2; exit 1; }
mkdir -p "$OUT/plain" "$OUT/inject"
[ -e "$OUT/DONE" ] || [ -e "$OUT/HALT.json" ] && { echo "Final marker exists in $OUT" >&2; exit 1; }

unset COLDWORLDS_WOTAN_WINDOW
export PYTHONPATH=. OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMBA_NUM_THREADS=1 PYTHONWARNINGS=ignore

# CW-CR-005 safeguard 1: verify frozen pipeline & warm numba cache before any production star runs
"$PY" -m src.pipeline_freeze verify "$FREEZE" --check-env || {
  echo '{"reason":"pipeline_freeze verify failed before launch"}' > "$OUT/HALT.json"
  exit 1
}

git rev-parse HEAD > "$OUT/git-sha.txt"
date -u +%FT%TZ >> "$OUT/started.txt"

job() {
  [ -s "$OUT/$1/$2.json" ] || timeout 3600 "$PY" -X faulthandler -m src.calib_campaign "$1" "$2" \
    --out "$OUT/$1/$2.json" > "$OUT/$1/$2.log" 2>&1
}
export -f job; export OUT PY

# CW-CR-005 safeguard 2: 4-host smoke stage (4/4 valid, 0 tracebacks) before releasing remaining 51 jobs
if [ ! -e "$OUT/smoke-passed.txt" ]; then
  head -4 "$J" | xargs -P 4 -L 1 bash -c 'job "$0" "$1"'
  head -4 "$J" | while read -r k c; do
    if [ ! -s "$OUT/$k/$c.json" ] || grep -q "Traceback" "$OUT/$k/$c.log"; then
      echo "{\"reason\":\"smoke job $k $c failed\"}" > "$OUT/HALT.json"
      exit 1
    fi
  done
  [ -e "$OUT/HALT.json" ] && exit 1
  date -u +%FT%TZ > "$OUT/smoke-passed.txt"
fi

xargs -P "${WORKERS:-16}" -L 1 bash -c 'job "$0" "$1"' < "$J"
worker_exit=$?
cp "$J" "$OUT/queue.txt"
exec "$PY" -m src.calv_completion "$OUT" "$OUT/queue.txt" "$worker_exit"
