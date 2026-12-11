"""Plot measured worker times only, not survey projections."""
import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

d = json.loads(Path(sys.argv[1]).read_text())
fig, ax = plt.subplots(figsize=(8.6, 4.6))
fig.subplots_adjust(left=.115, right=.96, top=.77, bottom=.16)
for group in d["by_pass_count"]:
    count = group["passes"]
    ys = sorted(p["worker_seconds"] / 60 for p in d["points"] if p["passes"] == count)
    offsets = [(.17 * (2*i/(len(ys)-1)-1) if len(ys)>1 else 0) for i in range(len(ys))]
    ax.scatter([count+i for i in offsets], ys, s=48, color="#207079", alpha=.82, zorder=3)
    mid = group["median_seconds"] / 60
    ax.hlines(mid, count-.25, count+.25, color="#172d38", linewidth=2, zorder=4)
ax.set(xticks=range(2, 7), xlabel="Number of searches of the same record", ylabel="Worker time (minutes)")
ax.grid(axis="y", color="#d9e4ea")
for side in ("top", "right"):
    ax.spines[side].set_visible(False)
fig.text(.08,.92,"Repeated searches took longer",fontsize=17,fontweight="bold")
fig.text(.08,.855,"32 pilot records. Each dot is one star; black lines mark group medians.",fontsize=10)
fig.savefig(sys.argv[2],dpi=145)
