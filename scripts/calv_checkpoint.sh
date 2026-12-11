#!/usr/bin/env bash
# CAL-V pilot checkpoint (captain, 2026-12-11, owner's fail-fast rule): pause the campaign once STOP_AT
# receipts exist (the queue is shuffled, so they are a random 25% sample), so the slice can be judged
# before the remaining ~16 h is committed. Resume later by relaunching scripts/run_calv.sh (it skips done jobs).
set -u
cd "$(dirname "$0")/.."
RUN=docs/reports/CAL-V/run
STOP_AT=${STOP_AT:-940}
SID=$1
while true; do
  n=$(ls $RUN/*/*.json 2>/dev/null | wc -l)
  if [ "$n" -ge "$STOP_AT" ]; then
    pkill -TERM -s "$SID"
    sleep 5
    pkill -KILL -s "$SID" 2>/dev/null
    find $RUN -name '*.tmp' -delete
    printf '{"paused_at_utc":"%s","receipts":%s,"reason":"pilot checkpoint: judge the 25%% slice before committing the rest"}\n' "$(date -u +%FT%TZ)" "$n" > $RUN/PAUSED.json
    exit 0
  fi
  [ -e $RUN/DONE ] || [ -e $RUN/HALT.json ] && exit 0
  sleep 30
done
