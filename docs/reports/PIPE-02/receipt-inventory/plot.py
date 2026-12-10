"""Plot saved TLS estimates from the receipt inventory, without fitting anything."""
import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

rows = json.loads(Path(sys.argv[1]).read_text())["peaks"]
points = [r for r in rows if r["tls_duration_hours"] is not None]
fig, ax = plt.subplots(figsize=(8.6, 4.6))
ax.scatter([r["period_days"] for r in points], [r["tls_duration_hours"] for r in points],
           s=80, color="#1b7a83", edgecolor="white", zorder=3)
ax.set_xlabel("Repeating interval (days)")
ax.set_ylabel("Estimated length of a dip (hours)")
fig.subplots_adjust(left=.12, right=.965, bottom=.14, top=.77)
fig.text(.12, .91, "Nine signals to check next", fontsize=17, fontweight="bold")
fig.text(.12, .84, "Saved search estimates, not independent evidence of a planet.",
         fontsize=10, color="#384457")
ax.grid(color="#e2e8f0", zorder=0)
for side in ("top", "right"):
    ax.spines[side].set_visible(False)
fig.savefig(sys.argv[2], dpi=145)
