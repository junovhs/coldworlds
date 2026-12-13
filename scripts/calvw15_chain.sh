#!/usr/bin/env bash
# CW-CR-001 Q1 chain: wait for CALV-W15 stage tune's final marker, check the seal, score DEC-27 Gate B1 with
# strict paired-injection accounting, record the verdict line in docs/runs/CALV-W15.md, and launch STAGE=hold
# only on a valid PASS. FAIL or INVALID: no launch (the DEC-27 fallback is the Execution Lead's next step).
# Waits on marker files, never pgrep (runbook lesson). Main checkout only.
set -u
cd "$(dirname "$0")/.."
D=docs/reports/CALV-W15
T=$D/tune
LOG=$D/chain.log
PY=/home/juno/coldworlds/.ishoo/venv-pipe01/bin/python
export PYTHONPATH=. OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMBA_NUM_THREADS=1
echo "$(date -u +%FT%TZ) chain waiting for $T/DONE or HALT.json" >> "$LOG"
while [ ! -e "$T/DONE" ] && [ ! -e "$T/HALT.json" ]; do sleep 60; done
now=$(date -u +%FT%TZ)
if [ -e "$T/HALT.json" ]; then
  echo "$now stage tune HALTED; B1 not scored; no launch" >> "$LOG"
  printf '\n- %s: stage tune halted (HALT.json); B1 not scored, stage hold not launched (chain).\n' "$now" >> docs/runs/CALV-W15.md
  exit 1
fi
seal_ok=$("$PY" -c "
import json; d=json.load(open('$T/DONE')); print(int(d['valid']==d['jobs']==1244 and not d['bad']))")
cp "$T/DONE" "$D/tune-seal.json"
if [ "$seal_ok" != 1 ]; then
  echo "$now tune seal not 1244/1244 valid; no launch" >> "$LOG"
  printf '\nB1 verdict: INVALID (stage tune seal not 1,244/1,244 valid; see tune-seal.json; chain %s, CW-CR-001 Q1)\n' "$now" >> docs/runs/CALV-W15.md
  exit 1
fi
"$PY" -m src.gate_b1 docs/reports/CAL-V/run "$T/inject" "$D/b1.json" --md "$D/b1.md" --jobs "$D/jobs-tune.txt" >> "$LOG" 2>&1
line=$("$PY" -c "
import json; s=json.load(open('$D/b1.json'))
print(f\"B1 verdict: {s['verdict']} (RT - v1 = {s['net_rt_minus_v1']:+d}, bar >= +20; 300-730 d {s['long_band_rt_minus_v1']:+d}, bar >= -2; scored {s['planted_total']}/{s['expected_jobs']} tune-side injections, excluded {s['excluded'] or 'none'}, accounting problems {len(s['accounting_problems'])}; report docs/reports/CALV-W15/b1.md; scored by scripts/calvw15_chain.sh at $now under CW-CR-001 Q1)\")")
printf '\n%s\n' "$line" >> docs/runs/CALV-W15.md
echo "$now $line" >> "$LOG"
case "$line" in
  "B1 verdict: PASS"*)
    STAGE=hold setsid nohup scripts/run_calvw15.sh > "$D/hold.log" 2>&1 < /dev/null &
    echo "$now stage hold launched (pid $!)" >> "$LOG" ;;
  *) echo "$now no launch: verdict not PASS" >> "$LOG" ;;
esac
