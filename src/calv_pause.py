"""CAL-19: the CAL-V 25% pause verdict, scored mechanically (docs/runs/CAL-V.md § Staging).

Written before the slice existed (2026-12-11 ~06:15 UTC); the criteria are the plan's, the flag definitions
below are fixed here so nothing is chosen after seeing results.

1 Runs clean   failures <= 2% of jobs, not counting skips (the frozen pipeline's refusals) or transient
               network errors (re-run, not diagnosed); a job whose log exists without a receipt and without
               a traceback was in flight when the watchdog paused the run (at most WORKERS of those are
               allowed; any beyond that count as timeouts, i.e. failures). Remaining time is projected from
               receipts per hour since the smoke stage passed; it must be <= 24 h.
2 Faint planets   DEC-14 recovers >= 70% of injections with target SNR >= 10 and >= 3 transits with data.
               Amended by DEC-18 (before the pause): with --mes <file> (src.calv_mes) the pass is judged on
               criterion 2-MES, >= 70% at MES >= 10 with >= 3 transits, and every such injection must have an
               MES; the as-written target-SNR result is still reported under "as_written".
3 Vetting has something to work with   edge proximity (any data-bearing event within 1.5 d of a gap or
               edge) or same-channel coincidence flags >= 50% of null false alarms (DEC-14-passing null
               peaks) while flagging <= 10% of recovered injections. Under 15 null false alarms: extend
               the pilot to 50%. Stop if both checks flag < 30% of null false alarms, or both > 25% of
               injections. Same-channel flag, fixed here: some event has >= 2 neighbours and >= 25% of
               the checked neighbours at |z| >= 3 (src.vetting_neighbours, z_cut 3). Pause judgment only:
               this is not a frozen vetting threshold.
Verdict: CONTINUE only if 1, 2 and 3 all pass; EXTEND if 3 has too few null false alarms (and 1, 2 pass);
otherwise STOP with the failing criteria named. Criterion 2 failing means "stop and diagnose" per the plan.
Usage: python -m src.calv_pause <run_dir> <queue.txt> <koi_csv> [--neighbours] [--neighbour-p P] [--workers N] [--mes mes.json] [out.json]
"""
import datetime as dt
import json
import re
import sys
from pathlib import Path

from src.calv_diag import diagnose
from src.calv_score import wilson
from src.vetting_tune import collect

WORKERS = 16
MAX_FAIL = 0.02
MAX_HOURS = 24.0
MIN_RECOVERY = 0.70
EDGE_DAYS = 1.5
NULL_FLAG_MIN, INJ_FLAG_MAX = 0.50, 0.10
STOP_NULL_BELOW, STOP_INJ_ABOVE = 0.30, 0.25
MIN_NULL_FA = 15
NET = re.compile(r"SSLError|ConnectionError|ReadTimeout|ConnectTimeout|RemoteDisconnected|"
                 r"IncompleteRead|HTTP(Error)?[^\n]{0,40}\b5\d\d\b|\b50[234]\b Server Error")


def _t(path):
    return dt.datetime.fromisoformat(Path(path).read_text().strip().replace("Z", "+00:00"))


def criterion1(run, queue):
    run = Path(run)
    receipts = list(run.glob("*/*.json"))
    status = {}
    for p in receipts:
        status[p] = json.loads(p.read_text()).get("status")
    ok = sum(s == "ok" for s in status.values())
    skipped = sum(s == "skipped" for s in status.values())
    network = failed = in_flight = 0
    for log in run.glob("*/*.log"):
        if log.with_suffix(".json").exists():
            continue
        text = log.read_text(errors="replace")
        if "Traceback" in text:
            network += bool(NET.search(text))
            failed += not NET.search(text)
        else:
            in_flight += 1
    failed += max(0, in_flight - WORKERS)
    jobs = ok + failed
    frac = failed / jobs if jobs else 0.0
    # Rate counts only receipts written since the (latest) smoke pass: after a relaunch, e.g. the 06:06 UTC
    # host crash, receipts from before the restart would otherwise inflate it.
    end, since = _t_paused(run), _t(run / "smoke-passed.txt")
    hours = (end - since).total_seconds() / 3600
    fresh = sum(p.stat().st_mtime >= since.timestamp() for p in receipts)
    rate = fresh / hours if hours > 0 else 0.0
    total = sum(1 for line in Path(queue).read_text().splitlines() if line.strip())
    remaining = max(total - len(receipts), 0)
    proj = remaining / rate if rate else float("inf")
    return {"pass": frac <= MAX_FAIL and proj <= MAX_HOURS, "ok": ok, "skipped": skipped, "failed": failed,
            "network": network, "in_flight": in_flight, "fail_fraction": frac, "receipts_per_hour": rate,
            "remaining_jobs": remaining, "projected_hours": proj}


def _t_paused(run):
    p = run / "PAUSED.json"
    if p.exists():
        return dt.datetime.fromisoformat(json.loads(p.read_text())["paused_at_utc"].replace("Z", "+00:00"))
    return dt.datetime.now(dt.timezone.utc)


def criterion2(run, mes=None):
    d = diagnose(run, mes)
    c = d["criterion2"]
    frac = c["recovered"] / c["n"] if c["n"] else 0.0
    out = {"pass": c["n"] > 0 and frac >= MIN_RECOVERY, "fraction": frac, **c}
    if mes is None:
        return out
    m = d["criterion2_mes"]
    mfrac = m["recovered"] / m["n"] if m["n"] else 0.0
    return {"pass": m["n"] > 0 and m["rows_without_mes"] == 0 and mfrac >= MIN_RECOVERY, "judged_on": "MES (DEC-18)",
            "fraction": mfrac, **m, "as_written": out, "by_mes": d["by_mes"]}


def same_channel_flag(coinc):
    return any(e["checked"] >= 2 and e["hits"] / e["checked"] >= 0.25 for e in coinc["events"] if e["checked"])


def edge_flag(row):
    return row.get("min_edge_days") is not None and row["min_edge_days"] < EDGE_DAYS


def _rate(flags):
    k, n = sum(flags), len(flags)
    return {"flagged": k, "n": n, "fraction": k / n if n else None, "wilson95": wilson(k, n)}


def criterion3(rows, coinc_flags=None):
    nulls = [r for r in rows if r["label"] == "null"]
    inj = [r for r in rows if r["label"] == "inj_recovered"]
    checks = {"edge": (_rate([edge_flag(r) for r in nulls]), _rate([edge_flag(r) for r in inj]))}
    if coinc_flags is not None:
        checks["same_channel"] = (_rate([coinc_flags[id(r)] for r in nulls]),
                                  _rate([coinc_flags[id(r)] for r in inj]))
    out = {"null_false_alarms": len(nulls), "recovered_injections": len(inj),
           "checks": {k: {"nulls": a, "injections": b} for k, (a, b) in checks.items()}}
    if len(nulls) < MIN_NULL_FA:
        return {**out, "pass": False, "branch": "EXTEND"}
    def f(x):
        return x["fraction"] if x["fraction"] is not None else 0.0
    good = any(f(a) >= NULL_FLAG_MIN and f(b) <= INJ_FLAG_MAX for a, b in checks.values())
    clear_fail = (all(f(a) < STOP_NULL_BELOW for a, _ in checks.values())
                  or all(f(b) > STOP_INJ_ABOVE for _, b in checks.values()))
    return {**out, "pass": good, "branch": "PASS" if good else "STOP-BAND-RULE" if clear_fail else "UNCLEAR"}


_NBR = {}


def _nbr_init(receipts, index, p_cut=None):
    _NBR["receipts"], _NBR["index"], _NBR["p_cut"] = receipts, index, p_cut


def _nbr_check(task):
    """One peak's same-channel coincidence (module level so a process pool can run it)."""
    import src.vetting_neighbours as vn
    kind, kic, pass_number, period = task
    r = _NBR["receipts"][(kind, kic)]
    peak = next(pk for pk in r["periodic"]["peaks"]
                if pk["iteration"] + 1 == pass_number and pk["period_days"] == period)
    if _NBR.get("p_cut") is None:
        return vn.coincidence(kic, r, peak, _NBR["index"])
    return vn.coincidence(kic, r, peak, _NBR["index"], p_cut=_NBR["p_cut"])


def neighbour_flags(run, rows, workers=16, detail=None, p_cut=None):
    """Same-channel flag per row. Neighbour choice is seeded per star and pass, so the pooled
    and sequential paths give identical answers; the pool only spreads the quarter fetches."""
    from src.vetting_neighbours import build_index
    receipts = {}
    for p in Path(run).glob("*/*.json"):
        r = json.loads(p.read_text())
        if r.get("status") == "ok":
            receipts[(r["kind"], int(r["archive_id"]))] = r
    index = build_index(receipts.values())
    tasks = [(row["kind"], row["kic"], row["pass_number"], row["period_days"]) for row in rows]
    if workers <= 1:
        _nbr_init(receipts, index, p_cut)
        results = [_nbr_check(t) for t in tasks]
    else:
        import multiprocessing as mp
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(workers, mp_context=mp.get_context("fork"),
                                 initializer=_nbr_init, initargs=(receipts, index, p_cut)) as ex:
            results = list(ex.map(_nbr_check, tasks))
    flags = {}
    for row, task, coinc in zip(rows, tasks, results):
        flags[id(row)] = same_channel_flag(coinc)
        if detail is not None:
            detail.append({"label": row["label"], "kind": task[0], "kic": task[1], "pass_number": task[2],
                           "period_days": task[3], "flag": flags[id(row)], **coinc})
    return flags


def verdict(run, queue, koi_csv, neighbours=False, mes=None, workers=16, p_cut=None):
    c1, c2 = criterion1(run, queue), criterion2(run, mes)
    rows = [r for r in collect(run, koi_csv) if r["label"] in ("null", "inj_recovered")]
    detail = []
    c3 = criterion3(rows, neighbour_flags(run, rows, workers, detail, p_cut) if neighbours else None)
    if neighbours:
        c3["same_channel_detail"] = detail
    if c1["pass"] and c2["pass"] and c3["pass"]:
        v = "CONTINUE"
    elif c1["pass"] and c2["pass"] and c3["branch"] == "EXTEND":
        v = "EXTEND"
    else:
        v = "STOP: " + ", ".join(n for n, c in (("1 runs clean", c1), ("2 faint planets", c2),
                                                ("3 vetting " + c3["branch"], c3)) if not c["pass"])
    return {"verdict": v, "criterion1": c1, "criterion2": c2, "criterion3": c3}


def main(argv):
    mes = None
    if "--mes" in argv:
        i = argv.index("--mes")
        mes = json.loads(Path(argv[i + 1]).read_text())
        argv = argv[:i] + argv[i + 2:]
    p_cut = None
    if "--neighbour-p" in argv:     # CAL-V Amendment 2: calibrated same-channel hits at p <= this
        i = argv.index("--neighbour-p")
        p_cut = float(argv[i + 1])
        argv = argv[:i] + argv[i + 2:]
    workers = 16
    if "--workers" in argv:
        i = argv.index("--workers")
        workers = int(argv[i + 1])
        argv = argv[:i] + argv[i + 2:]
    flags = [a for a in argv if a.startswith("--")]
    args = [a for a in argv if not a.startswith("--")]
    out = verdict(*args[:3], neighbours="--neighbours" in flags, mes=mes, workers=workers, p_cut=p_cut)
    text = json.dumps(out, indent=1, default=float)
    if len(args) > 3:
        Path(args[3]).write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main(sys.argv[1:])
