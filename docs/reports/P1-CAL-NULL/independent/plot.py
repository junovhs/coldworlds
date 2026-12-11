"""Show period and first appearance of the independently verified search flags."""
import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

peaks = json.loads(Path(sys.argv[1]).read_text())["passing_peaks"]
fig, ax = plt.subplots(figsize=(8.6, 4.6))
fig.subplots_adjust(left=.12, right=.96, top=.77, bottom=.25)
fig.text(.08,.92,"Noise mimicked planets on long orbits",fontsize=17,fontweight="bold")
fig.text(.08,.855,"26 flagged patterns on 25 of 320 flipped Kepler records. Before vetting.",fontsize=10)
ax.axvspan(.9*372.53,1.1*372.53,color="#f5d6a7",label="Within 10% of Kepler’s year")
ax.axvline(372.53,color="#96601c",linestyle=":",linewidth=1)
ax.scatter([r["period_days"] for r in peaks],[r["pass_number"] for r in peaks],
           color="#176e7a",edgecolor="white",s=72,zorder=3)
ax.set(xlim=(30,600),yticks=range(1,7),xlabel="Apparent time between dips (days)",
       ylabel="Search pass")
ax.grid(axis="y",color="#e2e8f0",zorder=0)
ax.legend(loc="upper center",bbox_to_anchor=(.5,-.25),frameon=False)
for side in ("top","right"):
    ax.spines[side].set_visible(False)
fig.savefig(sys.argv[2],dpi=145)
