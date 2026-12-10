"""Compare brightness in the window halfway from one primary dip to the next."""
import json,sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

r=json.loads(Path(sys.argv[1]).read_bytes())
fig,ax=plt.subplots(figsize=(9.8,5.0),facecolor="#101d2a")
ax.set_facecolor("#101d2a")
for i,x in enumerate(r["profiles"]):
    d=x["fixed_ephemeris_bls"]["depth_phased"]
    ax.errorbar(i,d["depth_ppm"],yerr=d["formal_error_ppm"],fmt="o",markersize=7,
                capsize=4,color="#ffbf79" if x["kic"]==4358823 else "#9dcfe9")
ax.axhline(0,color="#bac8d4",alpha=.6)
ax.set(ylabel="Halfway dip depth (parts per million)",xticks=list(range(4)),xticklabels=[
    f"{x['kic']}\n{x['period_days']:.0f}-day period" for x in r["profiles"]],ylim=(-100,1000))
ax.grid(axis="y",alpha=.2)
ax.tick_params(colors="#d5e3f0")
ax.yaxis.label.set_color("#d5e3f0")
for side in ax.spines.values(): side.set_visible(False)
fig.text(.08,.93,"Looking for a second dip halfway around",color="white",size=19,weight="bold")
fig.text(.08,.862,"Three checks were near zero. One showed a dip worth checking in individual cycles.",color="#d5e3f0",size=11)
fig.text(.08,.055,"Bars are formal errors only; they do not account for correlated noise or establish the cause.",color="#d5e3f0",size=10)
fig.subplots_adjust(left=.12,right=.95,top=.80,bottom=.24)
fig.savefig(sys.argv[2],dpi=150)
