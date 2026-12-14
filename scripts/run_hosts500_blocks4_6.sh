#!/usr/bin/env bash
# HOSTS-500 Blocks 4-6 sequential runner (final 250 hosts + 25 masked 2,000 ppm liveness controls).
# Cleared by Captain's Ruling CW-CR-008 (2026-12-14). Main checkout only (OPS-09); 16 workers; frozen v1 (3.0 d).
# Production `plain` searches are 100% untouched frozen v1; synthetic `inject` liveness controls use 2,000 ppm + --known-mask.
set -u
cd "$(dirname "$0")/.."
FREEZE=docs/orders/PIPELINE-FREEZE-V1.json
CTRLS=docs/reports/HOSTS-500/blocks-4-6-controls.json
SPECS=docs/reports/HOSTS-500/control-specs-b4-6
MASK=controls/novelty/catalog.json
PY=/home/juno/.cache/coldworlds/r6-venv/bin/python
LIVE_PY=/home/juno/coldworlds/.ishoo/venv-pipe01/bin/python

[ -x "$PY" ] || { echo "missing frozen venv $PY" >&2; exit 1; }
unset COLDWORLDS_WOTAN_WINDOW
export PYTHONPATH=. OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMBA_NUM_THREADS=1 PYTHONWARNINGS=ignore

# CW-CR-008 safeguard: verify frozen pipeline & warm numba cache before Block 4 launches
"$PY" -m src.pipeline_freeze verify "$FREEZE" --check-env || {
  echo "pipeline_freeze verify failed before Blocks 4-6 launch" >&2
  exit 1
}

job() {
  local extra=()
  [ "$1" = inject ] && extra=(--injection-from "$SPECS/$2.json" --known-mask "$MASK")
  [ -s "$OUT/$1/$2.json" ] || timeout 3600 "$PY" -X faulthandler -m src.calib_campaign "$1" "$2" \
    --out "$OUT/$1/$2.json" "${extra[@]}" > "$OUT/$1/$2.log" 2>&1
}
export -f job; export PY SPECS MASK

for B in 4 5 6; do
  OUT="docs/reports/HOSTS-500/block-$B"
  J="docs/reports/HOSTS-500/jobs-block-$B.txt"
  SUMMARY="docs/reports/HOSTS-500/block-$B-summary.json"
  export OUT

  [ -f "$J" ] || { echo "missing $J" >&2; exit 1; }
  mkdir -p "$OUT/plain" "$OUT/inject"

  if [ -e "$OUT/HALT.json" ]; then
    echo "HALT.json present in $OUT; refusing to continue" >&2
    exit 1
  fi

  if [ ! -e "$OUT/DONE" ]; then
    git rev-parse HEAD > "$OUT/git-sha.txt"
    date -u +%FT%TZ >> "$OUT/started.txt"
    "$LIVE_PY" -m src.live_feed publish >/dev/null 2>&1 || true

    xargs -P "${WORKERS:-16}" -L 1 bash -c 'job "$0" "$1"' < "$J"
    worker_exit=$?
    cp "$J" "$OUT/queue.txt"
    "$PY" -m src.calv_completion "$OUT" "$OUT/queue.txt" "$worker_exit" || {
      echo "Block $B failed completion seal" >&2
      exit 1
    }
  fi

  # Per-block §10.2 gate check (seal + CW-CR-007/008 liveness rule + artifact-surge tripwires)
  "$LIVE_PY" -m src.block_gate "$B" "$OUT" "$CTRLS" "$SUMMARY" || {
    echo "{\"reason\":\"Block $B failed block_gate; see $SUMMARY\"}" > "$OUT/HALT.json"
    "$LIVE_PY" -m src.live_feed publish >/dev/null 2>&1 || true
    exit 1
  }
  "$LIVE_PY" -m src.live_feed publish >/dev/null 2>&1 || true
done
echo "ALL BLOCKS 4-6 COMPLETE AND PASSED (500/500)"
