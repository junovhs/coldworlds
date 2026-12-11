"""Seal a CAL-V campaign folder: DONE only if every queued job has a parseable ok/skipped receipt."""
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path


def finalize(out: Path, queue: Path, worker_exit: int) -> bool:
    jobs = [tuple(line.split()) for line in queue.read_text().splitlines() if line.strip()]
    if len(set(jobs)) != len(jobs):
        raise ValueError("Duplicate jobs in queue")
    status, digests, bad = Counter(), {}, []
    for kind, kic in jobs:
        p = out / kind / f"{kic}.json"
        try:
            raw = p.read_bytes()
            d = json.loads(raw)
            if d["kind"] != kind or d["status"] not in ("ok", "skipped"):
                raise ValueError
            if d["status"] == "ok" and not d["periodic"]["peaks"]:
                raise ValueError
            status[kind, d["status"]] += 1
            digests[f"{kind}/{kic}"] = hashlib.sha256(raw).hexdigest()
        except (OSError, ValueError, KeyError, TypeError):
            bad.append(f"{kind}/{kic}")
    failed_logs = sorted(str(p.relative_to(out)) for p in out.glob("*/*.log")
                         if any(m in p.read_text(errors="replace") for m in ("Traceback", "Segmentation fault", "Fatal Python")))
    report = {"worker_exit": worker_exit, "jobs": len(jobs), "valid": len(digests), "bad": bad,
              "failed_logs": failed_logs, "by_kind": {f"{k}:{s}": n for (k, s), n in sorted(status.items())},
              "queue_sha256": hashlib.sha256(queue.read_bytes()).hexdigest(), "receipts": digests}
    ok = worker_exit == 0 and not bad and len(digests) == len(jobs)
    dest = out / ("DONE" if ok else "HALT.json")
    if (out / "DONE").exists() or (out / "HALT.json").exists():
        raise ValueError("Final marker exists")
    dest.write_text(json.dumps(report, indent=1) + "\n")
    return ok


if __name__ == "__main__":
    sys.exit(0 if finalize(Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3])) else 1)
