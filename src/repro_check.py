"""R6 reproducibility (DEC-17): rerun part of CAL-V in a clean pinned environment and compare receipts.

select   a frozen, seeded 500-job subset of CAL-V's finished jobs: 50 injections, 20 known-planet hosts and
         430 others (plain and null), so the rerun covers recovered planets, injections and noise.
compare  each rerun receipt against its CAL-V original. A job reproduces when both ran, the search found the
         same peaks in the same order (|dSDE| <= 0.1, |dP/P| <= 1e-4 for every peak), and the DEC-14
         candidate set is identical. R6 passes only if every job reproduces.
Usage: python -m src.repro_check select <calv_run> <queue.txt> <known-targets.txt> <jobs_out>
       python -m src.repro_check compare <calv_run> <rerun> <jobs.txt> <result.json>
"""
import json
import random
import sys
from pathlib import Path

from src.transit_consistency import passes

SEED = "coldworlds-r6-v1"
N_TOTAL, N_INJECT, N_KNOWN = 500, 50, 20
DSDE_MAX = 0.1
DPERIOD_MAX = 1e-4


def _ok(run, kind, kic):
    p = Path(run) / kind / f"{kic}.json"
    if not p.exists():
        return None
    r = json.loads(p.read_text())
    return r if r.get("status") == "ok" else None


def select(calv_run, queue, known, n=N_TOTAL, n_inject=N_INJECT, n_known=N_KNOWN):
    known = set(Path(known).read_text().split())
    done = [tuple(line.split()) for line in Path(queue).read_text().splitlines() if line.strip()]
    done = [j for j in done if _ok(calv_run, *j)]
    rng = random.Random(SEED)
    inject = sorted(j for j in done if j[0] == "inject")
    hosts = sorted(j for j in done if j[0] == "plain" and j[1] in known)
    rest = sorted(j for j in done if j[0] != "inject" and not (j[0] == "plain" and j[1] in known))
    if len(inject) < n_inject or len(hosts) < n_known or len(rest) < n - n_inject - n_known:
        raise ValueError(f"not enough finished jobs: {len(inject)} inject, {len(hosts)} hosts, {len(rest)} other")
    return rng.sample(inject, n_inject) + rng.sample(hosts, n_known) + rng.sample(rest, n - n_inject - n_known)


def compare_one(a, b):
    if a is None or b is None:
        return {"reproduced": False, "why": "missing or failed receipt"}
    pa, pb = a["periodic"]["peaks"], b["periodic"]["peaks"]
    if len(pa) != len(pb):
        return {"reproduced": False, "why": f"{len(pa)} vs {len(pb)} peaks"}
    dsde = max((abs(x["sde"] - y["sde"]) for x, y in zip(pa, pb)), default=0.0)
    dp = max((abs(y["period_days"] / x["period_days"] - 1) for x, y in zip(pa, pb)), default=0.0)
    same_cands = [passes(x) for x in pa] == [passes(y) for y in pb]
    ok = dsde <= DSDE_MAX and dp <= DPERIOD_MAX and same_cands
    why = "" if ok else f"dSDE {dsde:.3g}, dP/P {dp:.3g}, candidates {'same' if same_cands else 'differ'}"
    return {"reproduced": ok, "why": why, "dsde": dsde, "dp_over_p": dp}


def compare(calv_run, rerun, jobs):
    rows = []
    for line in Path(jobs).read_text().splitlines():
        kind, kic = line.split()
        rows.append({"kind": kind, "kic": int(kic), **compare_one(_ok(calv_run, kind, kic), _ok(rerun, kind, kic))})
    bad = [r for r in rows if not r["reproduced"]]
    return {"n": len(rows), "reproduced": len(rows) - len(bad), "passes": bool(rows) and not bad,
            "max_dsde": max((r.get("dsde", 0) for r in rows), default=0),
            "max_dp_over_p": max((r.get("dp_over_p", 0) for r in rows), default=0),
            "thresholds": {"dsde": DSDE_MAX, "dp_over_p": DPERIOD_MAX}, "not_reproduced": bad}


def main(argv):
    if argv[0] == "select":
        jobs = select(*argv[1:4])
        Path(argv[4]).parent.mkdir(parents=True, exist_ok=True)
        Path(argv[4]).write_text("".join(f"{k} {c}\n" for k, c in jobs))
        print(len(jobs), "jobs frozen to", argv[4])
    else:
        out = compare(*argv[1:4])
        Path(argv[4]).write_text(json.dumps(out, indent=1) + "\n")
        print(f"R6: {out['reproduced']}/{out['n']} reproduced, max dSDE {out['max_dsde']:.3g}, "
              f"max dP/P {out['max_dp_over_p']:.3g}: {'PASS' if out['passes'] else 'FAIL'}")


if __name__ == "__main__":
    main(sys.argv[1:])
