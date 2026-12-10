"""Exploratory Kepler periodic search; this does not score the control bench."""

import argparse
import json
from importlib.metadata import version

import numpy as np
from transitleastsquares import transitleastsquares
from wotan import flatten

from src.kepler_stream import long_cadence_keys, read_quarter


def search(kic: int) -> dict:
    keys = long_cadence_keys(kic)
    if not keys:
        raise ValueError(f"No long-cadence observations for KIC {kic}")
    segments = []
    for key in keys:
        lc = read_quarter(key)
        if int(lc.meta["TARGETID"]) != kic:
            raise ValueError(f"Unexpected target ID in {key}")
        t, f = lc.time.value, lc.flux.value
        ok = np.isfinite(t) & np.isfinite(f)
        if np.any(ok):
            segments.append(np.column_stack((t[ok], f[ok])))
    if not segments:
        raise ValueError(f"No usable cadences for KIC {kic}")
    t, f = np.concatenate(segments).T
    t, indices = np.unique(t, return_index=True)
    f = flatten(t, f[indices], method="biweight", window_length=3.0, break_tolerance=0.5)
    keep = np.isfinite(f) & (f > 0)
    result = transitleastsquares(t[keep], f[keep]).power(
        period_min=30, period_max=700, n_transits_min=2,
        use_threads=2, show_progress_bar=False, verbose=False,
    )
    return {
        "kic": kic, "objects": keys, "cadences": int(keep.sum()),
        "settings": {"window_days": 3.0, "gap_days": 0.5, "period_days": [30, 700], "min_transits": 2},
        "versions": {p: version(p) for p in ("lightkurve", "wotan", "transitleastsquares")},
        "best_peak": {"period_days": float(result.period), "epoch_bkjd": float(result.T0),
                      "duration_days": float(result.duration), "sde": float(result.SDE)},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kic", type=int)
    args = parser.parse_args()
    print(json.dumps(search(args.kic), allow_nan=False, indent=2))
