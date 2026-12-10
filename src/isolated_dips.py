"""Run Nuance on one normalized, sorted observing segment; emit exploratory peaks."""
import json
import sys
from importlib.metadata import version

import jax
import numpy as np
from nuance.linear_search import linear_search
from scipy.signal import find_peaks
from tinygp import GaussianProcess
from tinygp.kernels.quasisep import Exp

jax.config.update("jax_enable_x64", True)


def find_dips(time, flux):
    t, y = np.asarray(time, dtype=float), np.asarray(flux, dtype=float)
    keep = np.isfinite(t) & np.isfinite(y)
    t, y = t[keep], y[keep]
    if not 30 <= len(t) <= 6000 or np.any(np.diff(t) <= 0):
        raise ValueError("Use 30–6,000 sorted, unique finite cadences per segment")
    med = np.median(y)
    if med <= 0:
        raise ValueError("Expected positive median flux")
    y = y / med
    diff = np.diff(y)
    white = max(.00001, 1.4826 * np.median(abs(diff - np.median(diff))) / 2**.5)
    correlated = max(white, 1.4826 * np.median(abs(y - 1)))
    gp = GaussianProcess(Exp(scale=1., sigma=correlated), t, diag=white**2)
    durations = np.geomspace(.08, 1., 10)
    _, depth, var = map(np.asarray, linear_search(t, y, gp=gp, progress=False)(t, durations))
    score = np.divide(depth, np.sqrt(np.maximum(var, 0)), out=np.zeros_like(depth), where=var > 0)
    best_duration = np.argmax(score, axis=1)
    best_score = score[np.arange(len(t)), best_duration]
    peaks = sorted(find_peaks(best_score)[0], key=lambda i: best_score[i], reverse=True)
    events = []
    for i in peaks:
        j = best_duration[i]
        d = durations[j]
        if best_score[i] <= 0 or any(abs(t[i]-e["epoch"]) < max(d, e["duration_days"]) for e in events):
            continue
        window = abs(t-t[i]) <= d/2
        if window.sum() < 3 or t[i]-t[0] < d or t[-1]-t[i] < d:
            continue
        events.append(dict(epoch=float(t[i]), duration_days=float(d), depth=float(depth[i,j]),
                           snr=float(best_score[i]), samples_in_window=int(window.sum())))
        if len(events) == 5:
            break
    return dict(cadences=len(t), events=events, versions={p:version(p) for p in ("nuance", "jax", "tinygp")},
                settings=dict(duration_grid_days=durations.tolist(), gp_scale_days=1., white=white, correlated=correlated))


if __name__ == "__main__":
    x = json.load(sys.stdin)
    print(json.dumps({"source":x["source"],"time_format":x["time_format"],**find_dips(x["time"],x["flux"])},
                     allow_nan=False, indent=2))
