"""Visualize coverage of the five already recovered long-period planted signals."""
import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

rows = [r for r in json.loads(Path(sys.argv[1]).read_text())["matches"]
        if 300 <= r["truth_period_days"] <= 700]
fig, ax = plt.subplots(figsize=(8.6, 4.7))
fig.subplots_adjust(left=.13, right=.96, top=.77, bottom=.24)
fig.text(.08,.92,"Practice signals can have sparse coverage too",fontsize=16,fontweight="bold")
fig.text(.08,.855,"Five already-recovered planted signals with long intervals; none is a new planet.",fontsize=10)
for sparse, label, color, mark in [
    (True,"One window in one set of alternating dips","#bc6632","D"),
    (False,"At least two windows in each set","#207079","o"),
]:
    subset = [r for r in rows if (min(r["data_windows_by_epoch_parity"]) == 1) == sparse]
    ax.scatter([r["truth_period_days"] for r in subset],
               [r["truth_depth_ppm"]/10000 for r in subset], s=96, color=color, marker=mark,
               label=label, zorder=3)
ax.set(xlabel="Planted interval (days)",ylabel="Planted dip depth (%)")
ax.grid(color="#e2e8f0")
for side in ("top","right"):
    ax.spines[side].set_visible(False)
ax.legend(loc="upper center",bbox_to_anchor=(.5,-.23),ncols=1,frameon=False,fontsize=9)
fig.savefig(sys.argv[2],dpi=145)
