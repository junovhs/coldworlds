"""CAL-24: freeze the ordered pool of fresh Kepler FGK stars for CAL-16 (fresh nulls) and CAL-22 (fresh injections).

Frozen before any CAL-V result is scored, so no result can steer which stars are used. Stars come from the grind
list's shards in order (P1-KEP-02, then 03, then 04; the CAL-V panel took P1-KEP-02 up to index 1290), minus:
  - every star in any list used so far (PRIOR_LISTS below, which includes all of P1-KEP-01 and the CAL-V panel),
  - every KOI host (any disposition) and every Kepler EB (Kirk et al. 2016) in the frozen novelty catalogue,
the same exclusions as the CAL-V panel. Quarter coverage is checked by the frozen pipeline at search time: a star
with fewer than 8 usable quarters gets a "skipped" receipt, and the next pool star replaces it (in order).

Use: CAL-16 takes stars from the front of `pool` in order; CAL-22 takes the next ones after CAL-16's last.
Sizes are set by those issues; the order is fixed here. Never rewrite the output file.
"""
import gzip
import hashlib
import json
import sys
from pathlib import Path

SHARDS = ("shards/P1-KEP-02.json", "shards/P1-KEP-03.json", "shards/P1-KEP-04.json")
PRIOR_LISTS = (
    "shards/P1-KEP-01.json", "shards/P1-KEP-01-pilot.json", "shards/P1-CAL.json", "shards/READY-01-repilot32.json",
    "shards/P1-CAL-scramble500-targets.txt", "shards/P1-HOSTS-targets.json",
    "docs/reports/CAL-V/panel-targets.txt", "docs/reports/CAL-V/known-targets.txt", "docs/reports/CAL-V/fp-targets.txt",
    "docs/reports/P1-CAL-NULL/full256-targets.txt", "docs/reports/P1-CAL-NULL/pilot32-targets.txt",
    "docs/reports/P1-CAL-NULL/scramble32-targets.txt", "docs/reports/READY-01/flipped-confirm-targets.txt",
    "docs/reports/READY-01/inverted-extension-targets.txt", "docs/reports/READY-01/inverted-smoke-targets.txt",
    "docs/reports/P1-CAL-scramble-pilot-readiness/koi-ids.csv.gz",
)
CATALOGUE = "controls/novelty/catalog.json"
OUT = "docs/reports/CAL-V/fresh-pool.json"
POOL_SIZE = 2400


def _sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def ids_in(path):
    """Every KIC in a list file: plain text, gzipped CSV, or one of the shard/host JSON shapes."""
    p = Path(path)
    if p.suffix == ".gz":
        lines = gzip.open(p, "rt").read().split()
        return {int(x) for x in lines if x.isdigit()}
    if p.suffix == ".txt":
        return {int(x) for x in p.read_text().split() if x.isdigit()}
    d = json.loads(p.read_text())
    out = set()
    for t in d.get("targets", []):
        out.add(int(t["archive_id"]))
    out |= {int(x) for x in d.get("host_ids", [])}
    out |= {int(x) for x in d.get("held_out_control_hosts", [])}
    if not out:
        raise ValueError(f"no ids found in {path}")
    return out


def excluded():
    used = set()
    for p in PRIOR_LISTS:
        used |= ids_in(p)
    cat = json.loads(Path(CATALOGUE).read_text())
    koi_eb = {int(r["kepid"]) for r in cat["rows"] if r["source"] in ("koi", "eb", "eb2")}
    return used, koi_eb


def build(size=POOL_SIZE):
    used, koi_eb = excluded()
    pool, seen = [], set()
    for s in SHARDS:
        for t in json.loads(Path(s).read_text())["targets"]:
            k = int(t["archive_id"])
            if k in seen or k in used or k in koi_eb:
                continue
            seen.add(k)
            pool.append(k)
            if len(pool) == size:
                break
        if len(pool) == size:
            break
    if len(pool) < size:
        raise ValueError(f"only {len(pool)} fresh stars available")
    return {"schema": "coldworlds.fresh-pool.v1", "issue": "CAL-24", "size": size,
            "order": "shard order of P1-KEP-02, -03, -04; CAL-16 takes from the front, CAL-22 next",
            "shards": {s: _sha(s) for s in SHARDS}, "prior_lists": {p: _sha(p) for p in PRIOR_LISTS},
            "catalogue": {CATALOGUE: _sha(CATALOGUE), "excluded_sources": ["koi", "eb", "eb2"]},
            "n_prior_ids": len(used), "n_koi_eb_ids": len(koi_eb), "pool": pool}


def freeze(path=OUT, size=POOL_SIZE):
    path = Path(path)
    if path.exists():
        raise FileExistsError(f"{path} exists; the pool is frozen")
    path.write_text(json.dumps(build(size), indent=0) + "\n")
    return _sha(path)


if __name__ == "__main__":
    print(freeze(*(sys.argv[1:2] or [OUT])))
