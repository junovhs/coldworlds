import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

r = json.loads(Path(sys.argv[1]).read_text())
a, = r["first_peak_differences"]
prior = a["earlier"]["period_days"]
replay = a["iteration_one"]["period_days"]
fig, ax = plt.subplots(figsize=(8.7, 4))
fig.subplots_adjust(left=.24, right=.94, bottom=.218, top=.71)
ax.axvspan(660, 700, color="#dfedf0", zorder=0)
ax.axvline(700, color="#294151", ls="--", lw=1.2)
ax.scatter([prior, replay], [1, 0], color=["#bd642d", "#21727c"], s=95, zorder=2)
for x, y in [(prior, 1), (replay, 0)]:
    ax.annotate(f"{x:.1f} d", (x, y), xytext=(8, 7), textcoords="offset points", fontsize=10)
ax.set_xlim(660, 750)
ax.set_ylim(-.4, 1.4)
ax.set_yticks([1, 0], ["Original pass", "First pass in replay"])
ax.set_xlabel("Strongest repeating interval (days)   •   dashed line = 700-day reporting boundary")
for side in ("top", "right", "left"):
    ax.spines[side].set_visible(False)
ax.tick_params(axis="y", length=0)
fig.text(.075, .91, "One of 255 replays changed its leading signal", fontsize=16, fontweight="bold")
fig.text(.075, .826, "The other 254 matched exactly. A separate run record is still missing.",
         fontsize=10, color="#3d485d")
fig.savefig(sys.argv[2], dpi=144)
