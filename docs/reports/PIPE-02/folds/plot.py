"""Render a fixed-orbit diagnostic, no fitting or classification."""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import binned_statistic

root = Path(__file__).parent
fig, axes = plt.subplots(2, 2, figsize=(11.8, 8.3), facecolor="#111a26")
for ax, kic, title in zip(axes.flat, (4813563, 12734905, 3117123, 8331644),
                          ("Kepler-1026 b · confirmed", "KIC 12734905 · unvetted",
                           "KIC 3117123 · unvetted", "KIC 8331644 · unvetted")):
    d = json.loads((root / f"{kic}.json").read_bytes())
    profile = d["folded_profile"]
    t, y = np.asarray(profile["delta_days"]) * 24, (np.asarray(profile["relative_flux"]) - 1) * 1e6
    duration = d["duration_days"] * 24
    median, edges, _ = binned_statistic(t, y, statistic="median", bins=30)
    ax.set_facecolor("#111a26")
    ax.axvspan(-duration / 2, duration / 2, color="#75c7ed", alpha=.12)
    ax.scatter(t, y, c="#a9b9ce", s=5, alpha=.23)
    ax.scatter((edges[:-1]+edges[1:])/2, median, c="#f7c779", s=24)
    ax.axhline(0, color="#96aab9", linewidth=.7, alpha=.55)
    ax.set_xlabel("Hours from predicted midpoint", color="#e5ecf3")
    ax.set_title(f"{title}\n{d['period_days']:.1f}-day repeat interval", color="#ecf0f5", pad=8)
    ax.tick_params(colors="#b9c8d7")
    for spine in ax.spines.values():
        spine.set_color("#354657")
    y_min, y_max = np.percentile(y, [1, 99])
    ax.set_ylim(y_min, y_max)
for ax in axes[:, 0]:
    ax.set_ylabel("Brightness change (parts per million)", color="#e5ecf3")
fig.text(.08,.94,"Stacking the dips to check their shape",color="white",size=19,weight="bold")
fig.text(.08,.05,"Gray: native measurements (axes show middle 98%). Gold: bin medians. Blue: predicted dip window.",color="#bacbda",size=10)
fig.subplots_adjust(top=.86,bottom=.13,left=.10,right=.97,wspace=.24,hspace=.55)
fig.savefig(sys.argv[1],dpi=150)
