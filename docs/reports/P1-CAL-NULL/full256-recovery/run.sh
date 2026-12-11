#!/usr/bin/env bash
# CAL-03 recovery (captain, 2026-12-11): re-run the one record whose worker segfaulted in full256 (KIC 5552002).
# Same code and flags as scripts/run_null_full256.sh; full256/ itself is never modified.
set -u
cd /home/juno/coldworlds
export PYTHONPATH=. OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMBA_NUM_THREADS=1 PYTHONWARNINGS=ignore
OUT=docs/reports/P1-CAL-NULL/full256-recovery
for attempt in 1 2 3; do
  /home/juno/coldworlds/.ishoo/venv-pipe01/bin/python -X faulthandler -m src.sde_calibration 5552002 --full --out $OUT/5552002.json > $OUT/5552002.attempt$attempt.log 2>&1
  rc=$?; echo "attempt $attempt exit $rc $(date -u +%FT%TZ)" >> $OUT/attempts.txt
  [ $rc -eq 0 ] && [ -s $OUT/5552002.json ] && { echo ok > $OUT/DONE; exit 0; }
done
echo '{"reason":"KIC 5552002 failed 3 attempts"}' > $OUT/HALT.json
