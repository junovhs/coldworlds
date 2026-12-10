"""Plot exact-binomial summaries from the verified CAL statistics report."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BG="#101b2a"
WHITE="#edf5ff"
MUTED="#b8cdde"
BLUE="#8bd6ef"
GOLD="#f2bf79"


def style(ax, xlabel, ylabel):
    ax.set_facecolor(BG)
    ax.set_xlabel(xlabel, color=WHITE, labelpad=9)
    ax.set_ylabel(ylabel, color=WHITE)
    ax.tick_params(colors=MUTED)
    ax.grid(axis="y", color=MUTED, alpha=.20)
    for spine in ax.spines.values():
        spine.set_visible(False)


def point(ax, x, r, col):
    f=r["fraction"]
    if f is None:
        return
    lo,hi=r["ci95"]
    ax.errorbar(x,f*100,yerr=[[100*(f-lo)],[100*(hi-f)]],fmt="o",ms=7,
                elinewidth=1.4,capsize=4,color=col)


def completeness(r, path):
    fig, axes=plt.subplots(1,2,figsize=(11.8,5.5),facecolor=BG)
    for ax,key,xlabel,labels in zip(axes,
               ["recovery_by_depth_ppm","recovery_by_period_days"],
               ["Depth of planted dip (parts per million)","Time between planted dips (days)"],
               [["<1,000","1,000–4,999","≥5,000"],["30–99", "100–299","300–700"]]):
        base=r["all_completed"][key]; qualified=r["at_least_eight_quarters"][key]
        for i,(cohort,sensitivity) in enumerate(zip(base,qualified)):
            point(ax,i-.11,cohort,BLUE)
            point(ax,i+.11,sensitivity,GOLD)
            if cohort["total"]:
                ax.text(i,-9,f"{cohort['count']}/{cohort['total']}",color=BLUE,ha="center",fontsize=10)
        ax.set(xticks=range(len(labels)),xticklabels=labels,xlim=(-.45,len(labels)-.55),ylim=(-14,108))
        style(ax,xlabel,"Practice planets recovered (%)")
    fig.text(.08,.936,"Which practice planets did the search find?",fontsize=21,weight="bold",color=WHITE)
    fig.text(.08,.872,"We added artificial dips to real Kepler observations and checked what the search recovered.",fontsize=11,color=MUTED)
    fig.text(.08,.052,"Blue: all completed trials. Gold: at least eight observing quarters. Bars: exact 95% intervals.",fontsize=10,color=MUTED)
    fig.subplots_adjust(left=.09,right=.96,top=.81,bottom=.18,wspace=.26)
    fig.savefig(path,dpi=155)


def noise(r,path):
    fig,ax=plt.subplots(figsize=(9.8,5.3),facecolor=BG)
    for d in r["flipped_first_pass_only"]["curve"]:
        point(ax,d["sde_min"],d,GOLD if d["sde_min"]==12 else BLUE)
    ax.axvline(12,color=GOLD,alpha=.45,linestyle="--")
    style(ax,"Minimum search score (SDE); other rules held fixed","Flipped records flagged (%)")
    fig.text(.09,.94,"How often did noise get through on the first pass?",fontsize=18,weight="bold",color=WHITE)
    fig.text(.09,.872,"We turned downward fluctuations into bumps in 320 independent Kepler records, then ran one search pass.",fontsize=10,color=MUTED)
    fig.text(.09,.045,"Gold: the frozen score cutoff. Bars: exact 95% intervals. This is not a full-pipeline false-alarm curve.",fontsize=10,color=MUTED)
    fig.subplots_adjust(left=.11,right=.96,top=.81,bottom=.18)
    fig.savefig(path,dpi=150)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("statistics",type=Path)
    p.add_argument("completeness_plot",type=Path)
    p.add_argument("noise_plot",type=Path)
    a=p.parse_args()
    data=json.loads(a.statistics.read_bytes())
    completeness(data,a.completeness_plot)
    noise(data,a.noise_plot)
