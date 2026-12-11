#!/usr/bin/env bash
# OPS-13 (captain, 2026-12-11): build docs/reports/P1-CAL-NULL/full256-sealed/ from the 255 original full256
# receipts plus the re-run receipt for KIC 5552002 (full256-recovery/). full256/ itself is never modified.
# The combined set is sealed by src.null_completion exactly like a normal run (OPS-12).
set -eu
cd "$(dirname "$0")/.."
SRC=docs/reports/P1-CAL-NULL/full256
REC=docs/reports/P1-CAL-NULL/full256-recovery
OUT=docs/reports/P1-CAL-NULL/full256-sealed
TARGETS=docs/reports/P1-CAL-NULL/full256-targets.txt
[ -f "$REC/DONE" ] && [ -s "$REC/5552002.json" ] || { echo "Recovery not complete" >&2; exit 1; }
[ ! -e "$OUT" ] || { echo "$OUT exists; refusing to overwrite" >&2; exit 1; }
mkdir -p "$OUT"
while read -r id; do
  if [ "$id" = 5552002 ]; then cp "$REC/5552002.json" "$OUT/"; else cp "$SRC/$id.json" "$OUT/"; fi
done < "$TARGETS"
python3 - "$SRC" "$REC" "$OUT" <<'PY'
import hashlib, json, sys
from pathlib import Path
src, rec, out = map(Path, sys.argv[1:])
h = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
json.dump({"schema": "coldworlds.full256-recovery-provenance.v1",
           "original_run": str(src), "original_done_sha256": h(src/"DONE"),
           "recovered": {"kic": 5552002, "from": str(rec), "receipt_sha256": h(rec/"5552002.json"),
                         "attempts": (rec/"attempts.txt").read_text().splitlines(),
                         "git_sha": (rec/"git-sha.txt").read_text().strip()},
           "copied_unchanged": 255},
          open(out/"provenance.json.txt", "w"), indent=2)
PY
/home/juno/coldworlds/.ishoo/venv-pipe01/bin/python -m src.null_completion "$OUT" "$TARGETS" 0
