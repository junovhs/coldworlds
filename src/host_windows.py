"""HOSTS-16: check the HOSTS-META seal and build the hashed kepler_window3 table.

The seal check is independent of src.host_metadata.seal: it re-reads the roster, the run's queue and every
receipt, recomputes each receipt's SHA-256 and requires it to match the sealed digest. The window values come
from the frozen selection v1 function (src.host_selection.kepler_window on src.host_metadata.segments_to_times),
so nothing about the selection method changes here. A host without a valid sealed receipt gets no row and is
listed under "missing" (an L5 'unreadable' rejection later, never imputed).

Usage: python -m src.host_windows docs/reports/HOSTS-META/run shards/P1-HOSTS-targets.json OUT.json
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

from src.host_metadata import SCHEMA as META_SCHEMA, segments_to_times, valid
from src.host_selection import kepler_window

SCHEMA = "coldworlds.host-windows.v1"


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def check_seal(run, roster_ids):
    """Return (sealed digests, problems). Problems is empty only if the seal is complete and true."""
    run = Path(run)
    problems = []
    done, halt = run / "DONE", run / "HALT.json"
    if halt.exists():
        problems.append("HALT.json present")
    if not done.exists():
        return {}, problems + ["no DONE marker"]
    seal = json.loads(done.read_text())
    if seal.get("schema") != META_SCHEMA:
        problems.append(f"seal schema {seal.get('schema')!r}")
    queue = [int(x) for x in (run / "queue.txt").read_text().split()]
    if sorted(queue) != sorted(int(k) for k in roster_ids) or len(set(queue)) != len(queue):
        problems.append("queue differs from roster")
    if seal.get("queue_sha256") != sha(run / "queue.txt"):
        problems.append("queue digest mismatch")
    digests = seal.get("receipts", {})
    if seal.get("bad"):
        problems.append(f"{len(seal['bad'])} hosts sealed as bad")
    if seal.get("jobs") != len(queue) or seal.get("valid") != len(digests):
        problems.append("seal counts inconsistent")
    for k in queue:
        p = run / f"{k}.json"
        if str(k) not in digests:
            problems.append(f"{k}: no sealed digest")
        elif not p.exists() or sha(p) != digests[str(k)]:
            problems.append(f"{k}: receipt changed since seal")
        elif not valid(p, k):
            problems.append(f"{k}: receipt invalid")
    return digests, problems


def window_row(path, kic):
    d = json.loads(Path(path).read_text())
    score, bands, *_ = kepler_window(segments_to_times(d["segments"]))
    quarters = sorted({p["quarter"] for p in d["products"] if p.get("quarter") is not None})
    return {"kic": int(kic), "receipt_sha256": sha(path), "n_cadences": d["n_cadences"],
            "n_quarters": len(quarters), "kepler_window3": score,
            **{f"window_{k.replace('-', '_')}": v for k, v in bands.items()}}


def build(run, roster_path):
    roster = json.loads(Path(roster_path).read_text())["host_ids"]
    digests, problems = check_seal(run, roster)
    rows, missing = [], []
    for k in sorted(int(x) for x in roster):
        p = Path(run) / f"{k}.json"
        if str(k) in digests and p.exists() and sha(p) == digests[str(k)] and valid(p, k):
            rows.append(window_row(p, k))
        else:
            missing.append(k)
    body = {"schema": SCHEMA, "roster": str(roster_path), "roster_sha256": sha(roster_path),
            "seal_sha256": sha(Path(run) / "DONE") if (Path(run) / "DONE").exists() else None,
            "function": "src.host_selection.kepler_window v1 (frozen, DEC-33)",
            "seal_problems": problems, "n_roster": len(roster), "n_rows": len(rows), "missing": missing,
            "rows": rows}
    body["rows_sha256"] = hashlib.sha256(json.dumps(rows, sort_keys=True, separators=(",", ":"))
                                         .encode()).hexdigest()
    return body


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("run")
    ap.add_argument("roster")
    ap.add_argument("out")
    a = ap.parse_args(argv)
    body = build(a.run, a.roster)
    Path(a.out).write_text(json.dumps(body, indent=1, sort_keys=True) + "\n")
    print(json.dumps({k: body[k] for k in ("n_roster", "n_rows", "rows_sha256")}
                     | {"missing": len(body["missing"]), "seal_problems": body["seal_problems"][:10]}))
    return 0 if not body["seal_problems"] and not body["missing"] else 1


if __name__ == "__main__":
    sys.exit(main())
