import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

receipt = json.loads(Path(sys.argv[1]).read_bytes())
counts = receipt["counts_by_peak"]
keys = ["known_false_positive", "spacecraft_period_veto", "catalogued_signal",
        "known_control_pass", "unvetted"]
labels = ["Known false positives", "Near a spacecraft period", "Known catalogue signals",
          "Known planet control", "Need further vetting"]
fig, ax = plt.subplots(figsize=(8.5, 4.2), layout="constrained")
bars = ax.barh(labels, [counts[k] for k in keys], color=["#777b86"]*4+["#147c78"])
ax.bar_label(bars, padding=4)
ax.invert_yaxis()
ax.set_xlim(0, max(counts.values())+7)
ax.set_xlabel("Search peaks (a star can have more than one)")
ax.set_title("What the first vetting step found across 32 Kepler stars")
ax.spines[["right", "top"]].set_visible(False)
fig.savefig(sys.argv[2], dpi=160)
