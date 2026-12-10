import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

data = json.loads(Path(sys.argv[1]).read_text())["diagnostic_linkage"]
labels = ["Folded light curve", "Odd/even & half-orbit dip", "Pixel center shift",
          "Pixel difference image", "Probability smoke test"]
keys = ["fold", "fixed_ephemeris", "centroid_moments", "difference_image", "triceratops_smoke"]
match = [data[key].get("sealed_diagnostic_only", 0) for key in keys]
other = [sum(data[key].values()) - x for x, key in zip(match, keys)]
fig, ax = plt.subplots(figsize=(9, 4.7))
fig.subplots_adjust(left=.29, right=.965, top=.76, bottom=.25)
ax.barh(labels, match, color="#207079", label="Matches the sealed search")
ax.barh(labels, other, left=match, color="#c0692d", label="Uses a different search record")
for i, (a, b) in enumerate(zip(match, other)):
    ax.text(a+b+.07, i, str(a+b), va="center")
ax.invert_yaxis()
ax.set_xlim(0, 4.55)
ax.set_xticks(range(5))
ax.set_xlabel("Diagnostic records, not stars")
ax.legend(loc="upper center", bbox_to_anchor=(.49, -.28), ncols=2, frameon=False, fontsize=9)
for side in ("top", "right"):
    ax.spines[side].set_visible(False)
fig.text(.08, .92, "Which checks follow the original signal?", fontsize=17, fontweight="bold")
fig.text(.08, .855, "A matching record is traceable, but it isn't a calibrated vetting result.",
         fontsize=10, color="#3d485d")
fig.savefig(sys.argv[2], dpi=140)
