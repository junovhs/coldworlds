#!/usr/bin/env bash
# R1-MASK: CAL-V's 246 known-planet hosts searched again with the PIPE-04 known-planet mask (tier B, plan docs/runs/R1-MASK.md).
# Every catalogued KOI is masked except the host's confirmed 30-730 d KOIs, which are the planets R1 scores.
# 4-job smoke stage, then the queue. Main checkout only (OPS-09). Needs PIPE-05's bench attempt 5 logged first.
set -u
cd "$(dirname "$0")/.."
OUT=docs/reports/R1-MASK/run
J=docs/reports/R1-MASK/jobs.txt
CAT=controls/novelty/catalog.json
mkdir -p "$OUT/plain"
[ -e "$OUT/DONE" ] || [ -e "$OUT/HALT.json" ] && { echo "Final marker exists" >&2; exit 1; }
grep -q "^| 5 " docs/reports/P1-CTRL-01/attempts.md || { echo "Bench attempt 5 not logged" >&2; exit 1; }
git rev-parse HEAD > "$OUT/git-sha.txt"
date -u +%FT%TZ > "$OUT/started.txt"
export PYTHONPATH=. OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMBA_NUM_THREADS=1 PYTHONWARNINGS=ignore
PY=/home/juno/coldworlds/.ishoo/venv-pipe01/bin/python
job() {
  local kic=$1 keep=$2 args=()
  for k in ${keep//,/ }; do args+=(--keep-koi "$k"); done
  [ -s "$OUT/plain/$kic.json" ] || timeout 3600 "$PY" -X faulthandler -m src.calib_campaign plain "$kic" \
    --known-mask "$CAT" "${args[@]}" --out "$OUT/plain/$kic.json" > "$OUT/plain/$kic.log" 2>&1
}
export -f job; export OUT PY CAT
head -4 "$J" | xargs -P 4 -L 1 bash -c 'job "$0" "$1"'
for kic in $(head -4 "$J" | cut -d' ' -f1); do
  [ -s "$OUT/plain/$kic.json" ] || { echo "{\"reason\":\"smoke job $kic failed\"}" > "$OUT/HALT.json"; exit 1; }
done
date -u +%FT%TZ > "$OUT/smoke-passed.txt"
xargs -P "${WORKERS:-16}" -L 1 bash -c 'job "$0" "$1"' < "$J"
worker_exit=$?
cut -d' ' -f1 "$J" | sed 's/^/plain /' > "$OUT/queue.txt"
exec "$PY" -m src.calv_completion "$OUT" "$OUT/queue.txt" "$worker_exit"
