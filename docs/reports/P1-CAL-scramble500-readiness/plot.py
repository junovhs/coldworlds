"""Recreate the original-timeline diagnostic from its small curated receipt."""
import json
from pathlib import Path
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

d = json.loads(Path(sys.argv[1]).read_text())
fig, axs = plt.subplots(1,3,figsize=(12,4), sharey=True)
for a, row in zip(axs,d["windows"]):
    a.axvspan(-d["duration_days"]/2,d["duration_days"]/2,color="#d9e1e7")
    a.axhline(0,color="#87949b",lw=.6)
    for col,label,c in (("sap_flux","aperture flux","#3e7280"),("pdcsap_flux","corrected flux","#ab6227")):
        f = np.asarray(row["flux"][col]["relative"],float)
        a.scatter(row["delta_days"],(f-1)*100,s=7,alpha=.65,c=c, label=label)
    a.set_title(f'Event {row["event"]} • Q{row["quarter"]}\nOriginal day {row["original_epoch_bkjd"]:.2f}')
    a.set_xlabel("Days from mapped center")
axs[0].set_ylabel("Percent from local baseline")
handles, labels = axs[0].get_legend_handles_labels()
fig.legend(handles,labels,loc="lower center",ncol=2,frameon=False)
fig.subplots_adjust(top=.75,bottom=.23,left=.08,right=.98)
fig.suptitle("The three shuffled dips on Kepler’s original timeline",fontsize=17,fontweight="bold")
fig.savefig(sys.argv[2],dpi=145)
