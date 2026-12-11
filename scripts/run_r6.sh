#!/usr/bin/env bash
# R6 reproducibility rerun (DEC-17; GATE-02/GATE-08). Tier B (about 3 h at 8 workers), after CAL-V's DONE.
# Reruns a frozen 500-job subset of CAL-V in a clean venv built from requirements-grind.lock, with 8 workers
# (CAL-V used 16), into docs/reports/R6/run, then compares every receipt with its CAL-V original.
# Main checkout only (OPS-09). Never overwrites a final marker.
set -u
cd "$(dirname "$0")/.."
CALV=docs/reports/CAL-V/run
OUT=docs/reports/R6/run
JOBS=docs/reports/R6/jobs.txt
ENVDIR=${R6_ENV:-$HOME/.cache/coldworlds/r6-venv}
[ -e "$CALV/DONE" ] || { echo "CAL-V is not sealed; R6 waits for it" >&2; exit 1; }
[ -e "$OUT/DONE" ] || [ -e "$OUT/HALT.json" ] && { echo "Final marker exists" >&2; exit 1; }
mkdir -p "$OUT"
[ -s "$JOBS" ] || .ishoo/venv-pipe01/bin/python -m src.repro_check select "$CALV" docs/reports/CAL-V/queue.txt docs/reports/CAL-V/known-targets.txt "$JOBS" || exit 1
[ -x "$ENVDIR/bin/python" ] || scripts/build_clean_env.sh "$ENVDIR" > "$OUT/env-build.log" 2>&1 || { echo '{"reason":"clean env build failed"}' > "$OUT/HALT.json"; exit 1; }
"$ENVDIR/bin/pip" freeze > "$OUT/env-freeze.txt"
git rev-parse HEAD > "$OUT/git-sha.txt"
date -u +%FT%TZ > "$OUT/started.txt"
export PYTHONPATH=. OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMBA_NUM_THREADS=1 PYTHONWARNINGS=ignore
PY="$ENVDIR/bin/python"
job() { mkdir -p "$OUT/$1"; [ -f "$OUT/$1/$2.json" ] || timeout 3600 "$PY" -X faulthandler -m src.calib_campaign "$1" "$2" --out "$OUT/$1/$2.json" > "$OUT/$1/$2.log" 2>&1; }
export -f job; export OUT PY
xargs -P 8 -L 1 bash -c 'job "$0" "$1"' < "$JOBS"
"$PY" -m src.repro_check compare "$CALV" "$OUT" "$JOBS" docs/reports/R6/result.json
rc=$?
[ $rc -eq 0 ] && date -u +%FT%TZ > "$OUT/DONE" || echo "{\"reason\":\"R6 compare exit $rc\"}" > "$OUT/HALT.json"
