"""Generate a reproducible synthetic scramble proof using the regression fixture."""
from importlib.metadata import version
import json
from pathlib import Path
from runpy import run_path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from transitleastsquares import transitleastsquares

from src.sde_calibration import scramble_years

segments = run_path("tests/test_null_scramble.py")["planted_series"]()
shifted, mapping = scramble_years(4921121, segments)
fig, axes = plt.subplots(2, 1, figsize=(8.1, 5.2), sharex=True, layout="constrained")
runs = []
for ax, parts, label, color in zip(axes, (segments, shifted),
        ("Original synthetic record", "After reordering the four years"), ("#137e78", "#83504e")):
    t = np.concatenate([a[1] for a in parts])
    f = np.concatenate([a[2] for a in parts])
    order = np.argsort(t)
    res = transitleastsquares(t[order], f[order]).power(
        period_min=300, period_max=490, n_transits_min=2, use_threads=1,
        show_progress_bar=False, verbose=False)
    ax.plot(res.periods, res.power, color=color, linewidth=1)
    ax.axvline(400, color="0.44", linestyle="--", label="Planted 400-day period")
    ax.scatter(res.period, np.max(res.power), color=color, s=25, zorder=4,
               label=f"Strongest peak: {res.period:.1f} d")
    ax.set_ylabel("TLS score")
    ax.set_title(label, loc="left")
    ax.legend(loc="upper right", fontsize=8)
    runs.append({"label": label, "best_period_days": float(res.period), "sde": float(res.SDE),
                 "cadences": len(t)})
axes[-1].set_xlabel("Tested period (days)")
fig.suptitle("Can rearranging years break a planted planet’s rhythm?", fontsize=15)
fig.savefig(sys.argv[1], dpi=160)
receipt = {"synthetic_only": True, "planted_period_days": 400,
           "version_tls": version("transitleastsquares"), "permutation": mapping, "runs": runs}
Path(sys.argv[2]).write_text(json.dumps(receipt, indent=2) + "\n")
