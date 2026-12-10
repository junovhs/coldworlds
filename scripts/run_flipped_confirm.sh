#!/usr/bin/env bash
# READY-01 confirmation: first-pass TLS on flipped light curves of 320 fresh P1-KEP-01 stars
# (targets[500:820], disjoint from the pilot and from P1-CAL). The consistency rule was frozen
# at commit 8b4068f before this run; zero passes caps the false-alarm rate near 1% per star.
set -u
cd "$(dirname "$0")/.."
OUT=docs/reports/READY-01/flipped-confirm
mkdir -p "$OUT"
export PYTHONPATH=. OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMBA_NUM_THREADS=1 PYTHONWARNINGS=ignore
PY=/home/juno/coldworlds/.ishoo/venv-pipe01/bin/python
xargs -P "${WORKERS:-16}" -I{} sh -c "[ -f $OUT/{}.json ] || $PY -m src.sde_calibration {} --out $OUT/{}.json > $OUT/{}.log 2>&1" \
  < docs/reports/READY-01/flipped-confirm-targets.txt
echo done > "$OUT/DONE"
