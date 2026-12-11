#!/usr/bin/env bash
# CAL-04 approved search; launch detached from clean main only.
set -euo pipefail
cd "$(dirname "$0")/.."
[[ "$(git branch --show-current)" == main && -z "$(git status --porcelain)" ]] || { echo "Use clean main only" >&2; exit 1; }
OUT=docs/reports/P1-CAL-NULL/scramble500
TARGETS=shards/P1-CAL-scramble500-targets.txt
META=shards/P1-CAL-scramble500-metadata.json
PY=/home/juno/coldworlds/.ishoo/venv-pipe01/bin/python
exec 9>".ishoo/scramble500.lock"
flock -n 9 || { echo "Scramble run is already reserved" >&2; exit 1; }
if pgrep -f '[s]rc[.]sde_calibration|[s]rc[.]shard_run run' >/dev/null; then
  echo "Existing search worker detected; not starting another batch" >&2; exit 1
fi
export PYTHONPATH=. OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMBA_NUM_THREADS=1 PYTHONWARNINGS=ignore
"$PY" -m src.scramble_full_targets --replay "$META" >/dev/null
diff -u "$TARGETS" <(jq -r '.selected_archive_metadata[].kic' "$META")
mkdir "$OUT"  # An existing original must never be overwritten.
git rev-parse HEAD > "$OUT/git-sha.txt"
sha256sum "$TARGETS" "$META" > "$OUT/input-sha256.txt"
date -u +%FT%TZ > "$OUT/started-utc.txt"
printf '%s\n' "$$" > "$OUT/runner-pid.txt"
# 680 seconds for 32 records at the pilot's realized throughput; 500/32 × 1.5.
exec "$PY" -m src.run_scramble_batch "$TARGETS" "$OUT" --workers 16 --deadline-seconds 15938
