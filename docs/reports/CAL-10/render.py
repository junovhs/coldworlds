"""Render the CAL-10 receipt's disposition chart and public table."""
import json
from collections import Counter
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

d = json.loads(Path(sys.argv[1]).read_bytes())
rows = d["rows"]
for row in rows:
    status = {"initially_screened_out": "Existing Kepler-year period veto",
              "pending_recurrence": "Pending; repeated after masking",
              "pending_no_recurrence": "Pending", "stage3_cleared": "Stage 3 cleared"}[row["disposition"]]
    flag = "Flagged" if row["kepler_year_diagnostic"]["flagged"] else "—"
    print(f'| {row["null"]} | {row["kic"]} | {row["iteration"]+1} | {row["period_days"]:.2f} | '
          f'{row["with_data"]} | {status} | {flag} |')

modes = ["reflect", "scramble"]
labels = ["Flipped brightness", "Shuffled observing years"]
fig, ax = plt.subplots(figsize=(8.8, 3.65), layout="constrained")
counts = [Counter(r["disposition"] for r in rows if r["null"] == mode) for mode in modes]
vetoes = [c["initially_screened_out"] for c in counts]
pending = [c["pending_recurrence"] + c["pending_no_recurrence"] for c in counts]
ax.barh(labels, vetoes, color="#b4673c", label="Screened out")
ax.barh(labels, pending, left=vetoes, color="#236e77", label="Still needs follow-up")
for i, (a, b) in enumerate(zip(vetoes, pending)):
    if a:
        ax.text(a/2, i, str(a), va="center", ha="center", color="white", fontweight="bold")
    ax.text(a+b/2, i, str(b), va="center", ha="center", color="white", fontweight="bold")
ax.invert_yaxis()
ax.set(xlabel="Search flags (peaks, not distinct stars)", xlim=(0, 28), xticks=range(0, 29, 4))
ax.set_title("The first screen removed 4 of 29 noise look-alikes", loc="left", fontweight="bold")
ax.legend(loc="lower right", bbox_to_anchor=(1, 1.07), ncols=2, frameon=False)
for name in ("top", "right", "left"):
    ax.spines[name].set_visible(False)
fig.savefig(sys.argv[2], dpi=145)
