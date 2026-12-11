"""Write segment_context sidecars for null receipts made before CAL-V (no re-search; downloads only).

Usage: python -m src.context_backfill <targets.txt> <out_dir>
Writes <out_dir>/<KIC>.context.json = {"archive_id", "segment_context"} for each target, skipping ones done.
Lets the 320 reflected, 32 + 500 scrambled earlier null receipts join vetting calibration (R3 needs >= 3,000).
"""
import json
import sys
from pathlib import Path

from src.calib_campaign import _cached_lcs, segment_context


def main(targets, out):
    out.mkdir(parents=True, exist_ok=True)
    for kic in [int(x) for x in targets.read_text().split()]:
        dest = out / f"{kic}.context.json"
        if dest.exists():
            continue
        ctx = segment_context(_cached_lcs(kic))
        tmp = dest.with_suffix(".tmp")
        tmp.write_text(json.dumps({"archive_id": kic, "segment_context": ctx}) + "\n")
        tmp.replace(dest)


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
