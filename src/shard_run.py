"""Run one production shard (e.g. shards/P1-KEP-01.json) resumably, then seal and score injections.

  run    searches every star in the shard (one subprocess per star, resumable:
         stars with a receipt are skipped), injecting synthetic planets into
         the deterministic 5% subset. Injection truth is written to
         <out>/injections/, never into the search receipt.
  seal   hashes all receipts into <out>/sealed.json and writes a compact
         summary: stars done/failed, injection recovery, SDE>=7 peaks on
         un-injected stars (candidate/false-alarm pool for vetting).

Receipts land in <out>/receipts/<kic>.json; raw FITS never touches disk.
While running, <out>/progress.json says how far the run is (read by src/live_feed.py,
which publishes it to the public site).
"""
import argparse
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from src.control_bench import TLS_SDE_MIN, _digest, score_control, search_host

T_START = {"Kepler": 131.5, "TESS": 1325.0}   # first mission timestamp (BKJD / BTJD)


def one(mission, archive_id, out):
    from src.injection import plan
    truth = plan(archive_id, T_START[mission])
    receipt = search_host(mission, archive_id, {}, inject=truth)
    (out / "receipts" / f"{archive_id}.json").write_text(json.dumps(receipt, allow_nan=False))
    if truth:
        (out / "injections" / f"{archive_id}.json").write_text(json.dumps(truth))
    return receipt["runtime_s"]


def _subprocess(mission, archive_id, out):
    env = {**os.environ, "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "PYTHONWARNINGS": "ignore",
           "XLA_FLAGS": "--xla_cpu_multi_thread_eigen=false intra_op_parallelism_threads=1"}
    for _ in range(2):  # one in-place retry for transient archive/native failures
        r = subprocess.run([sys.executable, "-m", "src.shard_run", "one", mission, str(archive_id), "--out", str(out)],
                           env=env, capture_output=True, text=True)
        if r.returncode == 0:
            break
    if r.returncode:
        tail = [l for l in r.stderr.strip().splitlines() if "arn" not in l][-2:]
        raise RuntimeError(f"exit {r.returncode}: {' | '.join(tail)}")
    return float(r.stdout.strip() or 0)


GUARD_MIN_STARS = 200          # larger runs need an approved plan + passing pilot (docs/runs/README.md)
TRIP_MIN_DONE = 50
TRIP_MAX_FAIL = 0.05
TRIP_OVERRUN = 1.5


def readiness(shard, out, runs_dir=Path("docs/runs")):
    """Return expected_hours if the shard may start; raise SystemExit with the reason otherwise."""
    import re
    if len(shard["targets"]) <= GUARD_MIN_STARS:
        return None
    plan = runs_dir / f"{shard['shard']}.md"
    if not plan.exists():
        raise SystemExit(f"REFUSED: {len(shard['targets'])} stars needs run plan {plan} (docs/runs/README.md)")
    text = plan.read_text()
    status = re.search(r"Status:\s*(\w+)", text)
    hours = re.search(r"expected_hours:\s*([0-9.]+)", text)
    if not status or status.group(1).lower() not in ("approved", "running"):
        raise SystemExit(f"REFUSED: {plan} is not approved")
    if not hours:
        raise SystemExit(f"REFUSED: {plan} has no measured expected_hours")
    pc = out / "pilot-check.json"
    if not pc.exists() or not json.loads(pc.read_text()).get("go"):
        raise SystemExit(f"REFUSED: no passing pilot check at {pc}")
    return float(hours.group(1))


def _progress(out, **fields):
    """Atomically rewrite <out>/progress.json; the public live feed reads it."""
    path = out / "progress.json"
    data = json.loads(path.read_text()) if path.exists() else {}
    data.update(fields, updated_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=1))
    tmp.replace(path)


def run(shard_path, out, workers, limit=None):
    shard = json.loads(Path(shard_path).read_text())
    expected_hours = readiness(shard, out)
    for d in ("receipts", "injections"):
        (out / d).mkdir(parents=True, exist_ok=True)
    if (out / "HALT.json").exists():
        raise SystemExit(f"REFUSED: {out}/HALT.json exists; write root cause in the run plan, then remove it")
    quarantine = set((out / "quarantine.txt").read_text().split()) if (out / "quarantine.txt").exists() else set()
    todo = [(t["mission"], t["archive_id"]) for t in shard["targets"]
            if not (out / "receipts" / f"{t['archive_id']}.json").exists() and str(t["archive_id"]) not in quarantine]
    todo = todo[:limit] if limit else todo
    print(f"{shard['shard']}: {len(todo)} stars to search", flush=True)
    started, done, failed_n = time.time(), 0, 0
    total = len(shard["targets"])
    _progress(out, shard=shard["shard"], pid=os.getpid(), state="running",
              started_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(started)),
              stars_total=total, stars_before=sum((out / "receipts" / f"{t['archive_id']}.json").exists() for t in shard["targets"]),
              stars_this_run=len(todo), done=0, failed=0)

    def halt(reason):
        (out / "HALT.json").write_text(json.dumps({"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                                                   "reason": reason, "done": done, "failed": failed_n}, indent=1))
        print(f"HALT: {reason}", file=sys.stderr, flush=True)

    pool = ThreadPoolExecutor(max_workers=workers)
    futs = {pool.submit(_subprocess, m, a, out): a for m, a in todo}
    try:
        for fut in as_completed(futs):
            a = futs[fut]
            try:
                print(f"done {a} {fut.result():.0f}s", flush=True)
                done += 1
            except Exception as exc:  # retried once in place; second whole-run failure quarantines
                failed_n += 1
                failed = out / "failed.json"
                log = json.loads(failed.read_text()) if failed.exists() else {}
                log.setdefault(str(a), []).append(str(exc)[:300])
                failed.write_text(json.dumps(log, indent=1))
                if len(log[str(a)]) >= 2:
                    with open(out / "quarantine.txt", "a") as q:
                        q.write(f"{a}\n")
                print(f"FAILED {a}: {exc}", file=sys.stderr, flush=True)
            n = done + failed_n
            _progress(out, done=done, failed=failed_n)
            if n >= TRIP_MIN_DONE and failed_n / n > TRIP_MAX_FAIL:
                halt(f"failure rate {failed_n}/{n} > {TRIP_MAX_FAIL:.0%}")
                break
            if expected_hours and time.time() - started > TRIP_OVERRUN * expected_hours * 3600:
                halt(f"elapsed exceeds {TRIP_OVERRUN}x expected_hours={expected_hours}")
                break
    finally:
        pool.shutdown(wait=True, cancel_futures=True)
        halted = (out / "HALT.json").exists()
        finished = not halted and done + failed_n == len(todo)
        _progress(out, done=done, failed=failed_n, state="halted" if halted else "finished" if finished else "stopped")
    if (out / "HALT.json").exists():
        raise SystemExit(2)


def seal(shard_path, out):
    shard = json.loads(Path(shard_path).read_text())
    receipts = sorted((out / "receipts").glob("*.json"))
    inj_results, pool = [], []
    for rp in receipts:
        rec = json.loads(rp.read_text())
        ip = out / "injections" / rp.name
        if ip.exists():
            tr = json.loads(ip.read_text())
            row = {"pl_name": f"inj-{rec['archive_id']}", "pl_orbper_days": tr["period_days"],
                   "pl_tranmid_bjd": tr["epoch"] + 2454833.0, "pl_trandur_hr": tr["duration_hours"]}
            res = score_control(row, rec)
            inj_results.append({**{k: tr[k] for k in ("period_days", "radius_earth", "depth_approx")},
                                "transits_observed": res["transits_observed"], "recovered_by": res["recovered_by"]})
        else:
            for pk in rec["periodic"]["peaks"]:
                if pk["sde"] is not None and pk["sde"] >= TLS_SDE_MIN:
                    pool.append({"archive_id": rec["archive_id"], "iteration": pk["iteration"],
                                 "period_days": pk["period_days"], "epoch": pk["epoch"], "sde": pk["sde"],
                                 "depth": pk["depth"], "windows_with_data": sum(w["cadences"] >= 3 for w in pk["windows"])})
    n_rec = sum(r["recovered_by"] is not None for r in inj_results)
    summary = {"shard": shard["shard"], "shard_sha256": _digest(shard_path),
               "sealed_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
               "stars_total": len(shard["targets"]), "stars_processed": len(receipts),
               "quarantined": (out / "quarantine.txt").read_text().split() if (out / "quarantine.txt").exists() else [],
               "injections": {"n": len(inj_results), "recovered": n_rec, "results": inj_results},
               "sde_pool_uninjected": {"n_peaks": len(pool), "n_stars": len({p["archive_id"] for p in pool}),
                                       "peaks": sorted(pool, key=lambda p: -p["sde"])},
               "receipts": {p.name: _digest(p) for p in receipts}}
    import gzip  # one compact committed bundle; per-star receipt files stay out of git (.gitignore)
    with gzip.open(out / "receipts.jsonl.gz", "wt") as z:
        for rp in receipts:
            z.write(rp.read_text().strip() + "\n")
    summary["bundle_sha256"] = _digest(out / "receipts.jsonl.gz")
    (out / "sealed.json").write_text(json.dumps(summary, indent=1))
    return {k: v for k, v in summary.items() if k not in ("receipts", "sde_pool_uninjected")} | \
        {"sde_pool": {k: summary["sde_pool_uninjected"][k] for k in ("n_peaks", "n_stars")}}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run"); r.add_argument("shard", type=Path); r.add_argument("--out", type=Path, required=True)
    r.add_argument("--workers", type=int, default=16); r.add_argument("--limit", type=int)
    o = sub.add_parser("one"); o.add_argument("mission"); o.add_argument("archive_id", type=int)
    o.add_argument("--out", type=Path, required=True)
    s = sub.add_parser("seal"); s.add_argument("shard", type=Path); s.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    if a.cmd == "one":
        print(one(a.mission, a.archive_id, a.out))
    elif a.cmd == "run":
        run(a.shard, a.out, a.workers, a.limit)
    else:
        print(json.dumps(seal(a.shard, a.out), indent=1))
