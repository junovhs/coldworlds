"""Display repeated and non-repeated Kepler signals in sealed vetting cards."""
import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

cards = [json.loads(p.read_bytes()) for p in sorted(Path(sys.argv[1]).glob("[0-9]*.json"))]
fig, ax = plt.subplots(figsize=(9, 4.5), layout="constrained")
groups = ([], [])
seen = set()
for card in cards:
    for p in card["peaks"]:
        if p["outcome"] == "unvetted":
            i = int("variability_flag" in p)
            groups[i].append(p)
for i, (rows, label, color) in enumerate(zip(
        groups, ["Not flagged by this check", "Period returned after masking"], ["#4c6489", "#b76322"])):
    ax.scatter([p["period_days"] for p in rows], [p["iteration"]+1 for p in rows],
               alpha=.78, color=color, label=f"{label} ({len(rows)} peaks)")
ax.set_xscale("log")
ax.set_xticks([30, 50, 100, 200, 300, 500], ["30", "50", "100", "200", "300", "500"])
ax.set_yticks(range(1, 7))
ax.set_xlabel("Time between predicted dips (days, log scale)")
ax.set_ylabel("Search pass")
ax.set_title("Some short patterns come back after their predicted dips are removed")
ax.legend(loc="upper right")
ax.grid(alpha=.2)
fig.savefig(sys.argv[2], dpi=160)
