"""R9 (DEC-17): do our ephemerides for recovered known planets predict 2027 transits as well as we claim?

For each confirmed KOI that a DEC-14-passing peak recovers (period within 1%), project our ephemeris to the
transit nearest TARGET_BKJD (2027-07-01 00:00 UTC) and compare it with the archive ephemeris at the same
epoch. A planet agrees when |difference| <= 2 x sqrt(sigma_ours^2 + sigma_lit^2). R9 passes when at least
90% agree. This tests two things at once: TLS's period accuracy at long periods, and whether our error bars
are honest (overconfident bars fail as surely as wrong periods).

Our sigma: Carter et al. 2008 (ApJ 689, 499) per-transit mid-time precision
    sigma_t = (T / Q) * sqrt(tau / (2 T)),   tau = T * k / (1 + k),  k = sqrt(depth)
with T the duration and Q the transit's own SNR (TLS snr_per_transit; tau assumes b = 0, so it is the
smallest ingress and makes our bars, if anything, too tight). A weighted linear ephemeris over the transits
with data gives var(T0), var(P) and their covariance, propagated to the 2027 cycle.
Literature: cumulative KOI table (period, epoch and their errors), frozen with a SHA-256 by `fetch`.
Usage: python -m src.ephemeris_check fetch controls/ephemeris/koi-ephem.json <kic list file>
       python -m src.ephemeris_check score <run_dir> controls/ephemeris/koi-ephem.json [out.json]
"""
import hashlib
import json
import math
import sys
from pathlib import Path

from src.calv_score import wilson
from src.transit_consistency import passes

TARGET_BKJD = 2461587.5 - 2454833.0      # 2027-07-01 00:00 UTC in BJD - 2454833
AGREE_SIGMA = 2.0
PASS_FRACTION = 0.90
TAP = "https://exoplanetarchive.ipac.caltech.edu/TAP/sync"
QUERY = ("select kepid,kepoi_name,kepler_name,koi_disposition,koi_period,koi_period_err1,koi_period_err2,"
         "koi_time0bk,koi_time0bk_err1,koi_time0bk_err2 from cumulative where koi_disposition = 'CONFIRMED'")


def timing_sigma(duration, depth, snr):
    k = math.sqrt(max(depth, 1e-8))
    tau = duration * k / (1 + k)
    return duration / snr * math.sqrt(tau / (2 * duration))


def fit(peak):
    """Weighted linear ephemeris from one TLS peak: (T0, P, var T0, var P, cov) with T0 at transit 0."""
    snrs = peak["vetting"]["snr_per_transit"]
    depth = 1.0 - peak["depth"]
    pts = [(n, timing_sigma(peak["duration_days"], depth, q)) for n, q in enumerate(snrs)
           if q is not None and math.isfinite(q) and q > 0]
    if len(pts) < 2:
        return None
    w = [1 / s ** 2 for _, s in pts]
    s0, s1, s2 = sum(w), sum(wi * n for (n, _), wi in zip(pts, w)), sum(wi * n * n for (n, _), wi in zip(pts, w))
    det = s0 * s2 - s1 * s1
    return {"t0": peak["epoch"], "period": peak["period_days"],
            "var_t0": s2 / det, "var_p": s0 / det, "cov": -s1 / det}


def predict(eph, t=TARGET_BKJD):
    n = round((t - eph["t0"]) / eph["period"])
    tn = eph["t0"] + n * eph["period"]
    var = eph["var_t0"] + n * n * eph["var_p"] + 2 * n * eph.get("cov", 0.0)
    return tn, math.sqrt(max(var, 0.0))


def literature(row):
    sp = max(abs(row["koi_period_err1"] or 0), abs(row["koi_period_err2"] or 0))
    st = max(abs(row["koi_time0bk_err1"] or 0), abs(row["koi_time0bk_err2"] or 0))
    return {"t0": row["koi_time0bk"], "period": row["koi_period"], "var_t0": st * st, "var_p": sp * sp, "cov": 0.0}


def compare(ours, lit, t=TARGET_BKJD):
    t_ours, s_ours = predict(ours, t)
    t_lit, s_lit = predict(lit, t_ours)       # the literature transit nearest our predicted one
    sig = math.hypot(s_ours, s_lit)
    diff = t_ours - t_lit
    return {"t_ours": t_ours, "sigma_ours": s_ours, "t_lit": t_lit, "sigma_lit": s_lit, "diff_days": diff,
            "n_sigma": abs(diff) / sig if sig > 0 else math.inf, "agree": abs(diff) <= AGREE_SIGMA * sig}


def load(path):
    doc = json.loads(Path(path).read_text())
    if hashlib.sha256(json.dumps(doc["rows"], sort_keys=True).encode()).hexdigest() != doc["rows_sha256"]:
        raise ValueError(f"{path}: ephemeris rows do not match their recorded digest")
    out = {}
    for r in doc["rows"]:
        out.setdefault(int(r["kepid"]), []).append(r)
    return out


def score(run_dir, eph_path):
    cat = load(eph_path)
    rows = []
    for p in sorted((Path(run_dir) / "plain").glob("*.json")):
        r = json.loads(p.read_text())
        if r.get("status") != "ok" or int(r["archive_id"]) not in cat:
            continue
        good = [pk for pk in r["periodic"]["peaks"] if passes(pk)]
        for koi in cat[int(r["archive_id"])]:
            hit = [pk for pk in good if abs(pk["period_days"] / koi["koi_period"] - 1) <= 0.01]
            if not hit or koi["koi_time0bk"] is None:
                continue
            ours = fit(max(hit, key=lambda pk: pk["sde"]))
            if ours is None:
                continue
            rows.append({"kic": int(r["archive_id"]), "koi": koi["kepoi_name"], "name": koi.get("kepler_name"),
                         "period_ours": ours["period"], "period_lit": koi["koi_period"],
                         **compare(ours, literature(koi))})
    k = sum(r["agree"] for r in rows)
    return {"target_bkjd": TARGET_BKJD, "n": len(rows), "agree": k, "wilson95": wilson(k, len(rows)),
            "passes": bool(rows) and k / len(rows) >= PASS_FRACTION, "rows": rows}


def fetch(out, kics):
    import datetime
    import requests
    resp = requests.get(TAP, params={"query": QUERY, "format": "json"}, timeout=300)
    resp.raise_for_status()
    rows = sorted((r for r in resp.json() if int(r["kepid"]) in kics), key=lambda r: (r["kepid"], r["kepoi_name"]))
    doc = {"query": QUERY, "fetched": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
           "rows": rows, "rows_sha256": hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()}
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(json.dumps(doc, indent=0) + "\n")
    return len(rows)


def main(argv):
    if argv[0] == "fetch":
        kics = {int(x) for x in Path(argv[2]).read_text().split()}
        print(fetch(argv[1], kics), "rows")
    else:
        out = score(argv[1], argv[2])
        if len(argv) > 3:
            Path(argv[3]).write_text(json.dumps(out, indent=1) + "\n")
        print(json.dumps({k: v for k, v in out.items() if k != "rows"}, indent=1))
        for r in out["rows"]:
            print(f"{r['koi']:>10} P={r['period_ours']:.4f}/{r['period_lit']:.4f} diff={r['diff_days'] * 24:+.2f} h "
                  f"({r['n_sigma']:.1f} sigma) {'ok' if r['agree'] else 'DISAGREE'}")


if __name__ == "__main__":
    main(sys.argv[1:])
