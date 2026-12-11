"""Plot the observed odd/even window balance for the seven long-interval peaks."""
import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

rows = sorted((r for r in json.loads(Path(sys.argv[1]).read_text())["peaks"]
               if r["period_days"] >= 300), key=lambda r: r["period_days"])
labels = [f'{r["period_days"]:.1f} d' for r in rows]
a, b = (list(v) for v in zip(*(r["data_windows_by_epoch_parity"] for r in rows)))
fig, ax = plt.subplots(figsize=(8.6, 4.9))
fig.subplots_adjust(left=.15, right=.96, top=.78, bottom=.25)
fig.text(.08, .92, "Four signals have only one look at every other dip",
         fontsize=16, fontweight="bold")
fig.text(.08, .855, "Seven unflagged signals with intervals of 325–482 days.", fontsize=11)
ax.barh(labels, a, color="#217782", label="One set of alternating dips")
ax.barh(labels, b, left=a, color="#b96531", label="The other set")
ax.invert_yaxis()
ax.set(xlim=(0, 5.3), xticks=range(6), xlabel="Predicted windows with any usable brightness samples")
ax.legend(loc="upper center", bbox_to_anchor=(.5, -.25), ncols=2, frameon=False)
for side in ("top", "right"):
    ax.spines[side].set_visible(False)
fig.savefig(sys.argv[2], dpi=145)
