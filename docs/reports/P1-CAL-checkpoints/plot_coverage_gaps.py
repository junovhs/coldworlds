"""Plot usable coverage intervals for the below-minimum star and one comparison."""
import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

data=json.loads(Path(sys.argv[1]).read_bytes())
fig, ax=plt.subplots(figsize=(11,4.8),facecolor="#0f1926")
ax.set_facecolor("#0f1926")
for i,row in enumerate(data["examples"]):
    ax.broken_barh([(a,b-a) for a,b in row["coverage_bkjd"]], (i-.17,.34),
                   facecolors=("#f2ad69", "#8bd6ef")[i])
    n=len(row["quarters"])
    ax.text(128, i+.3, f"KIC {row['kic']} · {n} observing quarters",
            color="#e2edf6", fontsize=12, weight="bold")
    ax.hlines(i, 130, 1600, color="#7891a5", linewidth=.6, zorder=0)
ax.set(ylim=(-.5,1.7),xlim=(100,1630),yticks=[])
ax.tick_params(axis="x",colors="#c8d8ea")
ax.set_xlabel("Days since Kepler’s time reference (January 2009)",color="#eef4ff",labelpad=10)
for spine in ax.spines.values(): spine.set_visible(False)
fig.text(.09,.925,"The years Kepler wasn’t looking",color="white",weight="bold",size=21)
fig.text(.09,.85,"Colored intervals show where the records contain usable observations. Empty spans hide potential dips.",color="#c8d8ea",size=11)
fig.subplots_adjust(left=.09,right=.95,bottom=.22,top=.77)
fig.savefig(sys.argv[2],dpi=150)
