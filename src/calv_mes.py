"""CAL-20: duration-scale SNR (MES) of each CAL-V injection, measured on the light curve the search saw.

`target_snr` (src.calib_campaign) sets the planted depth from the star's white, per-bin scatter. Kepler noise is
red at transit timescales, so the same target SNR is easy on a quiet star and invisible on an active one. The
quantity that predicts detection is the Kepler-standard duration-scale SNR (MES-like):

  sigma_dur  robust scatter (1.4826 x MAD) of out-of-transit means over consecutive transit-duration bins
  beta       sigma_dur / (white scatter / sqrt(cadences per bin)): 1 for white noise, > 1 for red noise
  mes        mean in-transit depth x sqrt(transits with data) / sigma_dur
  white_snr  mean in-transit depth x sqrt(in-transit cadences) / white scatter (what target_snr aimed at)

Completeness for R2 is binned by `mes` (DEC-18). The light curve is rebuilt exactly as search_host builds it
(same products, injection, 30-min binning and Wotan biweight), so the numbers belong to what TLS searched.
Usage: python -m src.calv_mes <run_dir> <out.json> [--workers N] [KIC ...]   (resumable: done KICs are kept)
"""
import json
import sys
from pathlib import Path

import numpy as np


def _mad(x):
    return float(1.4826 * np.median(np.abs(x - np.median(x))))


def duration_noise(t, f, truth):
    """t, f: the flattened, binned light curve as searched; truth: the receipt's injection block."""
    t, f = np.asarray(t, float), np.asarray(f, float)
    period, t0, dur = truth["period_days"], truth["epoch"], truth["duration_hours"] / 24.0
    phase = ((t - t0 + 0.5 * period) % period) - 0.5 * period
    inn, oot = np.abs(phase) <= dur / 2, np.abs(phase) > dur
    white = _mad(f[oot])
    idx = np.floor((t[oot] - t[oot][0]) / dur).astype(int)
    _, inv, cnt = np.unique(idx, return_inverse=True, return_counts=True)
    means = np.bincount(inv, f[oot]) / cnt
    full = cnt >= 0.8 * np.median(cnt)          # partial bins at gaps would inflate the scatter
    sigma_dur = _mad(means[full])
    per_bin = float(np.median(cnt[full]))
    if not inn.any() or sigma_dur <= 0 or white <= 0:
        return {"n_in": int(inn.sum()), "transits": 0, "depth": None, "white_snr": 0.0, "beta": None,
                "sigma_dur": sigma_dur, "mes": 0.0}
    depth = float(1.0 - np.mean(f[inn]))
    transits = int(len(np.unique(np.round((t[inn] - t0) / period))))
    return {"n_in": int(inn.sum()), "transits": transits, "depth": depth,
            "white_snr": depth / white * float(np.sqrt(inn.sum())),
            "beta": sigma_dur / (white / np.sqrt(per_bin)), "sigma_dur": sigma_dur,
            "mes": depth / sigma_dur * float(np.sqrt(transits))}


def searched_curve(kic, truth):
    """Rebuild search_host's flattened curve for an injection (streams the products again)."""
    from wotan import flatten
    from src.blind_search import read_manifest_target
    from src.control_bench import TLS_BIN_DAYS, _bin
    from src.injection import model
    ts, fs = [], []
    for _, lc in read_manifest_target("Kepler", kic, {}):
        t, f = np.asarray(lc.time.value, float), np.asarray(lc.flux.value, float)
        ok = np.isfinite(t) & np.isfinite(f) & (f > 0)
        t, f = t[ok], f[ok]
        order = np.argsort(t)
        t, f = t[order], f[order]
        t, u = np.unique(t, return_index=True)
        f = f[u]
        if len(t) < 30:
            continue
        f = f / np.median(f) * model(t, truth)
        tb, fb = _bin(t, f, TLS_BIN_DAYS)
        flat = flatten(tb, fb, method="biweight", window_length=3.0, break_tolerance=0.5)
        k = np.isfinite(flat) & (flat > 0)
        ts.append(tb[k])
        fs.append(flat[k])
    t, f = np.concatenate(ts), np.concatenate(fs)
    order = np.argsort(t)
    return t[order], f[order]


def measure(receipt_path):
    r = json.loads(Path(receipt_path).read_text())
    truth = r["injection"]
    kic = int(r["archive_id"])
    row = duration_noise(*searched_curve(kic, truth), truth)
    return kic, {**row, "target_snr": truth["target_snr"], "period_days": truth["period_days"]}


def main(argv):
    from concurrent.futures import ProcessPoolExecutor
    workers = 1
    if "--workers" in argv:
        i = argv.index("--workers")
        workers = int(argv[i + 1])
        argv = argv[:i] + argv[i + 2:]
    run, out, only = Path(argv[0]), Path(argv[1]), set(argv[2:])
    done = json.loads(out.read_text()) if out.exists() else {}
    todo = [p for p in sorted((run / "inject").glob("*.json"))
            if p.stem not in done and (not only or p.stem in only)
            and json.loads(p.read_text()).get("status") == "ok"]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for kic, row in pool.map(measure, todo):
            done[str(kic)] = row
            out.write_text(json.dumps(done, indent=1, sort_keys=True) + "\n")
            print(kic, round(row["mes"], 1), row["beta"] and round(row["beta"], 2), flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
