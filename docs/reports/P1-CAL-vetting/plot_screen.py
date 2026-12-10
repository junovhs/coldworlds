"""Plot first-screen peak counts, not candidate or unique star counts."""
import json
from pathlib import Path
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

r=json.loads(Path(sys.argv[1]).read_bytes()); c=r["counts_by_peak"]
labels=["Already in the catalog", "Known false positives", "Near a spacecraft period", "Still need vetting"]
counts=[c["catalogued_signal"], c["known_false_positive"], c["spacecraft_period_veto"], c["unvetted"]]
fig,ax=plt.subplots(figsize=(10.4,4.8),facecolor="#111c2b")
ax.set_facecolor("#111c2b")
bars=ax.barh(labels,counts,color=["#7aafc6","#7aafc6","#7aafc6","#f3be7a"])
ax.invert_yaxis()
ax.bar_label(bars,color="#edf4fa",padding=6,fontsize=12,fontweight="bold")
ax.set_xlim(0,max(counts)*1.15)
ax.tick_params(colors="#d0dce9",length=0,labelsize=11)
ax.grid(axis="x",color="#8fa7bd",alpha=.17)
ax.set_axisbelow(True)
ax.set_xlabel("Number of possible repeating patterns",color="#d0dce9",labelpad=10)
for spine in ax.spines.values(): spine.set_visible(False)
fig.text(.06,.93,"What survived the first check?",color="white",size=20,weight="bold")
fig.text(.06,.866,f"{sum(counts)} possible patterns across {r['star_count']} stars. Some stars produced more than one.",color="#d0dce9",size=11)
fig.text(.06,.05,f"The {c['unvetted']} unchecked patterns are on {r['stars_remaining_unvetted']} stars. None has passed full vetting.",color="#d0dce9",size=10)
fig.subplots_adjust(left=.30,right=.95,top=.81,bottom=.20)
fig.savefig(sys.argv[2],dpi=150)
