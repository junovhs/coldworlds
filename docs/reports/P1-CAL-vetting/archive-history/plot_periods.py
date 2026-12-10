"""Overlay search periods and periods in Kepler's published DR25 event table."""
import json
from pathlib import Path
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

r=json.loads(Path(sys.argv[1]).read_bytes())
stars=r["tested_stars"]; indices={s:i for i,s in enumerate(stars)}
bg="#101d2a"; text="#deebf5"; fig,ax=plt.subplots(figsize=(10.5,6.2),facecolor=bg)
ax.set_facecolor(bg)
for data, key, marker, color, label in [
    (r["archive_rows"], "tce_period", "x", "#a1cbdc", "Kepler DR25 listed event"),
    (r["annotations"], "period_days", "o", "#ffc17d", "Our still-unvetted search peak")]:
    ax.scatter([q[key] for q in data], [indices[q.get("kepid",q.get("kic"))] for q in data],
               marker=marker,c=color,label=label,alpha=.78,s=35)
ax.set(xscale="log",yticks=range(len(stars)),yticklabels=[str(k) for k in stars])
ax.invert_yaxis()
ax.set_xlabel("Days between repeating dips (log scale)",color=text,labelpad=8)
ax.set_ylabel("Kepler star ID",color=text,labelpad=8)
ax.tick_params(colors=text)
ax.grid(axis="y",color=text,alpha=.15)
for side in ax.spines.values(): side.set_visible(False)
ax.legend(loc="center",bbox_to_anchor=(.5,-.28),ncols=2,labelcolor=text,frameon=False)
fig.text(.07,.94,"Did Kepler flag the same patterns?",color="white",size=20,weight="bold")
fig.text(.07,.88,"Different marks on the same row refer to the same star, not necessarily the same signal.",color=text,size=10)
fig.subplots_adjust(left=.13,right=.95,top=.82,bottom=.22)
fig.savefig(sys.argv[2],dpi=150)
