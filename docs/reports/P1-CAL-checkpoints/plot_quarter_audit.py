"""Render the distinct-quarter receipt audit, not a recovery or discovery plot."""
import json
import sys
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

a = json.loads(Path(sys.argv[1]).read_bytes())
fig, ax = plt.subplots(figsize=(11, 5.8))
fig.patch.set_facecolor("#0f1926")
ax.set_facecolor("#0f1926")
hist = Counter(len(r["quarters"]) for r in a["receipts"])
x = list(range(0, 19))
ax.axvspan(-0.5, 7.5, color="#d18b57", alpha=.12)
ax.bar(x, [hist[i] for i in x], color=["#efac69" if i < 8 else "#8bd6ef" for i in x])
ax.axvline(7.5, color="#efac69", linestyle="--", alpha=.85)
ax.set(xticks=x, xlim=(-.5, 18.5))
ax.grid(axis="y", color="#7891a5", alpha=.18)
ax.set_axisbelow(True)
for spine in ax.spines.values():
    spine.set_visible(False)
ax.tick_params(colors="#c8d8ea", length=0)
ax.set_xlabel("Distinct Kepler observing quarters with usable brightness measurements", color="#eef4ff", labelpad=9)
ax.set_ylabel("Stars checked so far", color="#eef4ff")
fig.text(.07, .93, "Years apart doesn’t mean years of coverage", color="white", weight="bold", size=21)
fig.text(.07, .863, f"{a['verified']} of {a['progress']['stars_total']} star records checked. A star needed at least eight observing quarters.", color="#c8d8ea", size=11)
fig.text(.07, .06, "Orange marks records below the minimum. Numbers are an in-progress coverage check, not a planet recovery count.", color="#c8d8ea", size=10)
for i,n in sorted(hist.items()):
    ax.annotate(str(n), (i, n), xytext=(0, 5), textcoords="offset points", ha="center", color="#eef4ff", size=9)
ax.margins(y=.14)
fig.subplots_adjust(left=.09, right=.96, top=.81, bottom=.19)
fig.savefig(sys.argv[2], dpi=140)
