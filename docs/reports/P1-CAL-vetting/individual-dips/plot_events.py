"""Show depths of individual events in chronological order; do not combine cycles."""
import json,sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
p=json.loads(Path(sys.argv[1]).read_bytes())
rows=sorted(p["individual_windows"],key=lambda row:row["epoch_bkjd"])
fig,ax=plt.subplots(figsize=(10.8,5.2),facecolor="#101d2a")
ax.set_facecolor("#101d2a")
for i,r in enumerate(rows):
    value=r["depth_ppm"]; color="#a3d7ef" if r["kind"]=="primary" else "#ffbe7a"
    if value is None:
        ax.text(i,700,"Not enough\ncoverage",ha="center",color=color,fontsize=9)
        continue
    ax.errorbar(i,value,yerr=r["formal_error_ppm"],fmt="o",ms=8,capsize=4,color=color)
    ax.annotate(f"{value:+.0f}",(i,value),xytext=(0,11 if value>=0 else -17),textcoords="offset points",
                ha="center",color=color,fontsize=10)
ax.axhline(0,color="#cfdaea",alpha=.65,linewidth=1)
ax.set(xticks=range(len(rows)),xticklabels=[
    f"Day {r['epoch_bkjd']:.0f}\n"+("Primary" if r["kind"]=="primary" else "Halfway") for r in rows],ylim=(-950,6200))
ax.set_ylabel("Measured drop in brightness (parts per million)",color="#dce7f1")
ax.tick_params(colors="#dce7f1")
ax.grid(axis="y",alpha=.18)
for s in ax.spines.values(): s.set_visible(False)
fig.text(.08,.93,"The halfway dimming changed from cycle to cycle",color="white",weight="bold",size=19)
fig.text(.08,.866,"Two windows got dimmer. The third was slightly brighter instead.",color="#dce7f1",size=11)
fig.text(.08,.055,"Days on Kepler’s mission clock. Bars show formal measurement errors, not calibrated significance.",color="#dce7f1",size=10)
fig.subplots_adjust(left=.13,right=.96,top=.80,bottom=.20)
fig.savefig(sys.argv[2],dpi=150)
