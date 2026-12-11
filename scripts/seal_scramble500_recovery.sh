#!/usr/bin/env bash
# OPS-18 (captain, 2026-12-11): build docs/reports/P1-CAL-NULL/scramble500-sealed/ from the 499 original
# scramble500-service receipts plus the DEC-16 re-run of KIC 9141881 (transient SSL error mid-download).
# scramble500-service/ is never modified. The combined set is sealed by src.null_completion like a normal run.
set -eu
cd "$(dirname "$0")/.."
SRC=docs/reports/P1-CAL-NULL/scramble500-service
REC=docs/reports/P1-CAL-NULL/scramble500-recovery
OUT=docs/reports/P1-CAL-NULL/scramble500-sealed
TARGETS=shards/P1-CAL-scramble500-targets.txt
KIC=9141881
[ -f "$REC/DONE" ] && [ -s "$REC/$KIC.json" ] || { echo "Recovery not complete" >&2; exit 1; }
[ -f "$SRC/HALT.json" ] || { echo "Original run did not halt; nothing to recover" >&2; exit 1; }
[ ! -e "$OUT" ] || { echo "$OUT exists; refusing to overwrite" >&2; exit 1; }
mkdir -p "$OUT"
while read -r id; do
  if [ "$id" = "$KIC" ]; then cp "$REC/$KIC.json" "$OUT/"; else cp "$SRC/$id.json" "$OUT/"; fi
done < "$TARGETS"
python3 - "$SRC" "$REC" "$OUT" "$KIC" <<'PY'
import hashlib, json, sys
from pathlib import Path
src, rec, out, kic = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4]
h = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
json.dump({"schema": "coldworlds.null-recovery-provenance.v1", "decision": "DEC-16",
           "original_run": str(src), "original_halt_sha256": h(src/"HALT.json"),
           "original_failure": "requests.exceptions.SSLError: DECRYPTION_FAILED_OR_BAD_RECORD_MAC during download",
           "recovered": {"kic": int(kic), "from": str(rec), "receipt_sha256": h(rec/f"{kic}.json"),
                         "attempts": (rec/"attempts.txt").read_text().splitlines(),
                         "git_sha": (rec/"git-sha.txt").read_text().strip(),
                         "original_git_sha": (src/"git-sha.txt").read_text().strip(),
                         "search_code_changed_between": False},
           "copied_unchanged": 499},
          open(out/"provenance.json.txt", "w"), indent=2)
PY
/home/juno/coldworlds/.ishoo/venv-pipe01/bin/python -m src.null_completion "$OUT" "$TARGETS" 0
