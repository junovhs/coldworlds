"""Go/no-go check on a shard pilot before committing the machine to a full shard.

Criteria are fixed here, before the pilot runs. Every criterion must pass, or the
full run doesn't start. The pilot stars are members of the real shard, so their
receipts are reused (the full run resumes past them).
"""
import gzip
import json
import sys
import time
from pathlib import Path

MAX_FAIL_FRAC = 0.02          # failures after the built-in retry
MIN_SEGMENTS = 8              # Kepler quarters per star (pool requires >= 1000 d span)
MIN_CADENCES = 20000
MIN_BIG_INJ_RECOVERY = 0.80   # injections with depth >= 1000 ppm (about >= 3.5 Earth radii on a Sun-like star)
MAX_SDE_POOL_FRAC = 0.30      # non-injected stars with any peak passing DEC-14 (SDE + per-transit consistency); above this, vetting load is unmanageable
VETTING_KEYS = {"snr", "odd_even_mismatch", "transit_depths", "distinct_transit_count"}


def check(shard_path, out, full_shard_path, workers):
    from src.control_bench import score_control
    from src.transit_consistency import passes

    pilot = [t["archive_id"] for t in json.loads(Path(shard_path).read_text())["targets"]]
    full_n = len(json.loads(Path(full_shard_path).read_text())["targets"])
    failed = json.loads((out / "failed.json").read_text()) if (out / "failed.json").exists() else {}
    recs, problems, inj, first_sde, sizes, runtimes = {}, [], [], [], [], []
    for a in pilot:
        rp = out / "receipts" / f"{a}.json"
        if not rp.exists():
            continue
        raw = rp.read_text(); sizes.append(len(raw))
        r = json.loads(raw); recs[a] = r; runtimes.append(r["runtime_s"])
        n_cad = sum(s["cadences"] for s in r["segments"])
        if len(r["segments"]) < MIN_SEGMENTS or n_cad < MIN_CADENCES or not r["coverage"]:
            problems.append(f"{a}: {len(r['segments'])} segments, {n_cad} cadences")
        peaks = r["periodic"]["peaks"]
        if peaks and not VETTING_KEYS <= set(peaks[0].get("vetting", {})):
            problems.append(f"{a}: vetting fields missing")
        if "inject" in raw.lower():
            problems.append(f"{a}: receipt mentions injection (truth leak)")
        ip = out / "injections" / f"{a}.json"
        if ip.exists():
            tr = json.loads(ip.read_text())
            row = {"pl_name": str(a), "pl_orbper_days": tr["period_days"], "pl_tranmid_bjd": tr["epoch"] + 2454833.0,
                   "pl_trandur_hr": tr["duration_hours"]}
            s = score_control(row, r)
            inj.append({"id": a, "depth_ppm": round(tr["depth_approx"] * 1e6), "period": round(tr["period_days"], 1),
                        "observed": s["transits_observed"], "by": s["recovered_by"]})
        else:
            first_sde.append(any(passes(p) for p in peaks))  # into the vetting pool under DEC-14
    missing = [a for a in pilot if a not in recs]
    big = [i for i in inj if i["depth_ppm"] >= 1000 and i["observed"] >= 1]
    big_rec = sum(i["by"] is not None for i in big) / len(big) if big else 0.0
    pool_frac = sum(first_sde) / len(first_sde) if first_sde else 1.0
    mean_rt = sum(runtimes) / len(runtimes) if runtimes else 0
    hours_full = full_n * mean_rt / workers / 3600
    crit = {
        f"failures <= {MAX_FAIL_FRAC:.0%}": (len(missing) / len(pilot) <= MAX_FAIL_FRAC, f"{len(missing)}/{len(pilot)} missing"),
        "every receipt complete, vetting fields saved, no truth leak": (not problems, problems[:5] or "ok"),
        f"big-injection recovery >= {MIN_BIG_INJ_RECOVERY:.0%}": (big_rec >= MIN_BIG_INJ_RECOVERY, f"{big_rec:.0%} of {len(big)}"),
        f"DEC-14 vetting pool <= {MAX_SDE_POOL_FRAC:.0%} of plain stars": (pool_frac <= MAX_SDE_POOL_FRAC, f"{pool_frac:.0%} of {len(first_sde)}"),
    }
    report = {"checked_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "pilot_stars": len(pilot),
              "go": all(ok for ok, _ in crit.values()),
              "criteria": {k: {"pass": ok, "value": v} for k, (ok, v) in crit.items()},
              "measured": {"mean_runtime_s_per_star_under_load": round(mean_rt), "workers": workers,
                           "projected_full_shard_hours": round(hours_full, 1),
                           "projected_bundle_mb": round(sum(sizes) / max(len(sizes), 1) * full_n / 1e6 / 5, 1)},
              "injections": inj, "failed": failed}
    return report


if __name__ == "__main__":
    shard, out, full, workers = sys.argv[1], Path(sys.argv[2]), sys.argv[3], int(sys.argv[4])
    r = check(shard, out, full, workers)
    (out / "pilot-check.json").write_text(json.dumps(r, indent=1))
    print(json.dumps({k: r[k] for k in ("go", "criteria", "measured")}, indent=1))
