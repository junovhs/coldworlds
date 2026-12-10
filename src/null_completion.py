"""Mark a null run complete only after verifying every worker and receipt."""
import argparse
import hashlib
import json
from pathlib import Path


def finalize(directory: Path, targets_file: Path, worker_exit: int) -> bool:
    done, halt = (directory / name for name in ("DONE", "HALT.json"))
    if done.exists() or halt.exists():
        raise ValueError("Refusing to overwrite an existing final marker")
    ids = [int(line) for line in targets_file.read_text().splitlines() if line.strip()]
    if not ids or len(set(ids)) != len(ids) or any(i <= 0 for i in ids):
        raise ValueError("Expected a nonempty, unique positive target list")
    expected = {f"{i}.json" for i in ids}
    present = {p.name for p in directory.glob("*.json")}
    hashes, invalid = {}, []
    for name in sorted(expected & present):
        path = directory / name
        try:
            raw = path.read_bytes()
            obj = json.loads(raw)
            if obj["archive_id"] != int(path.stem) or obj["search"] != "full" or not obj["periodic"]["peaks"]:
                raise ValueError("Wrong target, search tier or empty peaks")
            hashes[name] = hashlib.sha256(raw).hexdigest()
        except (OSError, ValueError, TypeError, KeyError):
            invalid.append(name)
    bad_logs = [
        p.name for p in sorted(directory.glob("*.log"))
        if any(marker in p.read_text(errors="replace")
               for marker in ("Traceback", "Segmentation fault", "core dumped"))
    ]
    report = {"worker_exit": worker_exit, "expected_count": len(ids), "valid_count": len(hashes),
              "missing": sorted(expected-present), "unexpected": sorted(present-expected),
              "invalid": invalid, "failed_logs": bad_logs,
              "target_list_sha256": hashlib.sha256(targets_file.read_bytes()).hexdigest(),
              "receipts": hashes}
    okay = worker_exit == 0 and len(expected) == len(hashes) and not report["unexpected"] and not bad_logs
    dest = done if okay else halt
    tmp = dest.with_suffix(".writing")
    tmp.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    tmp.replace(dest)
    return okay


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("targets", type=Path)
    parser.add_argument("worker_exit", type=int)
    args = parser.parse_args()
    raise SystemExit(0 if finalize(args.directory, args.targets, args.worker_exit) else 1)
