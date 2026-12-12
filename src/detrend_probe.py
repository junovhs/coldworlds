"""CAL-26: would a shorter detrending window rescue the red-noise R1 misses, and what would it cost?

Every R1 miss that measures far below its catalogue SNR sits on a star with strong correlated noise left after
the search's detrending (beta at the transit duration ~2.6, against ~1.2 for other planets; r1-ttv-check.md).
The search flattens with a wotan biweight of fixed 3.0 d window. A shorter window removes more stellar
variability but also eats into long transits. This probe measures, per confirmed planet, the duration-scale MES
(src.calv_mes.duration_noise, the quantity R2 is judged on, DEC-18) at the catalogue ephemeris after flattening
with each window in WINDOWS, with the host's other KOIs masked at 2x duration as CAL-29 did.

It is a measurement on the searched curve, not a search: no TLS is run and nothing here changes v1. A window
change is a search change (DEC-02) and would need a bench attempt, a fresh R1 run and new nulls.

  python -m src.detrend_probe MEASURED_JSON CATALOG OUT_JSON [--kois K1 K2 ...] [--workers 8]
  python -m src.detrend_probe report OUT_JSON OUT_MD
  python -m src.detrend_probe inject CALV_RUN OUT_JSON [WORKERS]   (CAL-V injections with >= 3 transits)
"""
import json
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

WINDOWS = (0.5, 0.75, 1.0, 1.5, 3.0)
DESIGN_MES = 10.0


def raw_segments(kic):
    from src.blind_search import read_manifest_target
    from src.control_bench import TLS_BIN_DAYS, _bin
    segs = []
    for _, lc in read_manifest_target("Kepler", kic, {}):
        t, f = np.asarray(lc.time.value, float), np.asarray(lc.flux.value, float)
        good = np.isfinite(t) & np.isfinite(f) & (f > 0)
        if np.count_nonzero(good) < 30:
            continue
        t, f = t[good], f[good] / np.median(f[good])
        segs.append(_bin(t, f, TLS_BIN_DAYS))
    if not segs:
        raise ValueError("No usable products")
    return segs


def flattened(segs, window):
    from wotan import flatten
    ts, fs = [], []
    for tb, fb in segs:
        flat = flatten(tb, fb, method="biweight", window_length=window, break_tolerance=0.5)
        ok = np.isfinite(flat)
        ts.append(tb[ok])
        fs.append(flat[ok])
    t, f = np.concatenate(ts), np.concatenate(fs)
    o = np.argsort(t)
    return t[o], f[o]


def _host(args):
    kic, planets, others = args
    from src.calv_mes import duration_noise
    try:
        segs = raw_segments(kic)
    except Exception as e:
        return [{**p, "error": f"{type(e).__name__}: {e}"} for p in planets]
    curves = {w: flattened(segs, w) for w in WINDOWS}
    out = []
    for p in planets:
        row = {**p, "by_window": {}}
        for w, (t, f) in curves.items():
            keep = np.ones(len(t), bool)
            for o in others:
                if o["name"].split()[0] == p["koi"]:
                    continue
                dt = (t - o["t0"] + o["period"] / 2) % o["period"] - o["period"] / 2
                keep &= np.abs(dt) > o["duration_days"]
            m = duration_noise(t[keep], f[keep], {"period_days": p["period"], "epoch": p["t0"],
                                                  "duration_hours": p["duration_hours"]})
            row["by_window"][str(w)] = {"mes": m["mes"], "beta": m["beta"], "depth": m["depth"]}
        out.append(row)
    return out


def recovered_kois(measured):
    """Planets CAL-V recovered at search stage, from the sealed run's receipts (as src.calv_score counts R1)."""
    from src.r1_mask_compare import found
    doc = json.loads(Path(measured).read_text())
    run_dir = Path(doc["run"])
    out = set()
    for r in doc["rows"]:
        p = run_dir / "plain" / f"{r['kic']}.json"
        if p.exists() and found(json.loads(p.read_text()), r["period"]):
            out.add(r["koi"])
    return out


def run(measured, catalog, out, kois, workers=8):
    rows = [r for r in json.loads(Path(measured).read_text())["rows"] if kois is None or r["koi"] in set(kois)]
    cat = [r for r in json.loads(Path(catalog).read_text())["rows"]
           if r["source"] == "koi" and r.get("period") and r.get("duration_days") and r.get("t0") is not None]
    by_host = defaultdict(list)
    for r in rows:
        by_host[r["kic"]].append({k: r[k] for k in ("kic", "koi", "period", "t0", "duration_hours", "koi_model_snr",
                                                    "mes", "beta")})
    jobs = [(kic, ps, [c for c in cat if c["kepid"] == kic]) for kic, ps in sorted(by_host.items())]
    res = []
    with ProcessPoolExecutor(workers) as ex:
        for part in ex.map(_host, jobs):
            res.extend(part)
    from src.r1_ttv_check import SUSPECT
    found = recovered_kois(measured)
    for r in res:
        r["group"] = ("recovered" if r["koi"] in found else "suspect_red_noise" if r["koi"] in SUSPECT
                      else "other_missed")
    doc = {"schema": "coldworlds.detrend-probe.v1", "windows": list(WINDOWS), "design_mes": DESIGN_MES,
           "rows": sorted(res, key=lambda r: r["koi"])}
    Path(out).write_text(json.dumps(doc, indent=1) + "\n")
    return doc


def summary(doc, group):
    """Per window: planets at MES >= 10, median MES ratio to the 3.0 d window."""
    rows = [r for r in doc["rows"] if not r.get("error") and r.get("group") == group]
    out = {}
    for w in doc["windows"]:
        k = str(w)
        mes = [r["by_window"][k]["mes"] for r in rows]
        ratio = [r["by_window"][k]["mes"] / r["by_window"]["3.0"]["mes"] for r in rows if r["by_window"]["3.0"]["mes"] > 0]
        out[k] = {"n": len(rows), "at_design": int(sum(m >= doc["design_mes"] for m in mes)),
                  "median_ratio_to_3d": float(np.median(ratio)) if ratio else None}
    return out


def report(doc):
    L = ["# CAL-26: detrending window probe", "",
         "Duration-scale MES at the catalogue ephemeris after a wotan biweight flatten with each window (the search "
         "uses 3.0 d). Measurement only, no search; produced by `python -m src.detrend_probe`.", ""]
    groups = sorted({r.get("group") for r in doc["rows"] if r.get("group")})
    for g in groups:
        s = summary(doc, g)
        L += [f"## {g}", "", "| Window (d) | Planets | At MES >= 10 | Median MES vs 3.0 d |", "|---|---|---|---|"]
        for w, v in s.items():
            L.append(f"| {w} | {v['n']} | {v['at_design']} | {v['median_ratio_to_3d']:.2f} |")
        L.append("")
    L += ["## Every planet", "", "| KOI | Group | Duration (h) | Catalogue SNR | " +
          " | ".join(f"MES {w} d" for w in doc["windows"]) + " |", "|---|---|---|---|" + "---|" * len(doc["windows"])]
    for r in doc["rows"]:
        if r.get("error"):
            L.append(f"| {r['koi']} | {r.get('group')} | error: {r['error'][:60]} |")
            continue
        L.append(f"| {r['koi']} | {r.get('group')} | {r['duration_hours']:.1f} | {r['koi_model_snr']} | " +
                 " | ".join(f"{r['by_window'][str(w)]['mes']:.1f}" for w in doc["windows"]) + " |")
    return "\n".join(L) + "\n"


# ---- injections: the same probe on CAL-V's planted planets (independent of the 290 R1 planets) ----

def _inject_job(path):
    from src.calv_mes import duration_noise
    from src.injection import model
    r = json.loads(Path(path).read_text())
    inj = r["injection"]
    try:
        segs = []
        for tb, fb in raw_segments_with(int(r["archive_id"]), lambda t: model(t, inj)):
            segs.append((tb, fb))
        out = {"kic": int(r["archive_id"]), "period": inj["period_days"], "duration_hours": inj["duration_hours"],
               "target_snr": inj["target_snr"], "by_window": {}}
        for w in WINDOWS:
            t, f = flattened(segs, w)
            m = duration_noise(t, f, inj)
            out["by_window"][str(w)] = {"mes": m["mes"], "beta": m["beta"], "depth": m["depth"]}
        return out
    except Exception as e:
        return {"kic": int(r["archive_id"]), "error": f"{type(e).__name__}: {e}"}


def raw_segments_with(kic, injector):
    """As raw_segments, with a multiplicative model applied to raw cadences before binning (as calib_campaign does)."""
    from src.blind_search import read_manifest_target
    from src.control_bench import TLS_BIN_DAYS, _bin
    segs = []
    for _, lc in read_manifest_target("Kepler", kic, {}):
        t, f = np.asarray(lc.time.value, float), np.asarray(lc.flux.value, float)
        good = np.isfinite(t) & np.isfinite(f) & (f > 0)
        if np.count_nonzero(good) < 30:
            continue
        t, f = t[good], f[good]
        o = np.argsort(t)
        t, f = t[o], f[o]
        t, u = np.unique(t, return_index=True)
        f = f[u]
        f = f / np.median(f) * injector(t)
        segs.append(_bin(t, f, TLS_BIN_DAYS))
    if not segs:
        raise ValueError("No usable products")
    return segs


def run_inject(run_dir, out, workers=16):
    paths = []
    for p in sorted((Path(run_dir) / "inject").glob("*.json")):
        r = json.loads(p.read_text())
        if r.get("status") == "ok" and r["injection"]["transits_with_data"] >= 3:
            paths.append(str(p))
    with ProcessPoolExecutor(workers) as ex:
        rows = list(ex.map(_inject_job, paths, chunksize=2))
    doc = {"schema": "coldworlds.detrend-probe-inject.v1", "windows": list(WINDOWS), "design_mes": DESIGN_MES,
           "rows": rows}
    Path(out).write_text(json.dumps(doc, indent=1) + "\n")
    return doc


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "inject":
        run_inject(a[1], a[2], int(a[3]) if len(a) > 3 else 16)
    elif a[0] == "report":
        Path(a[2]).write_text(report(json.loads(Path(a[1]).read_text())))
    else:
        w = int(a[a.index("--workers") + 1]) if "--workers" in a else 8
        kois = a[a.index("--kois") + 1:] if "--kois" in a else None
        if kois and "--workers" in kois:
            kois = kois[:kois.index("--workers")]
        run(a[0], a[1], a[2], kois, w)
