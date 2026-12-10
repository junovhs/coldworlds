"""Plot the control-bench scorecard: one row per control, observed transits, outcome."""
import json
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

COLORS = {"periodic": "#2a9d8f", "paired_dips": "#8ab17d", "single_dip": "#e9c46a", None: "#d1495b"}
LABELS = {"periodic": "Recovered: repeating signal", "paired_dips": "Recovered: two separate dips",
          "single_dip": "Recovered: one dip (only one in data)", None: "Missed"}


def main(score_path, png_path):
    s = json.load(open(score_path))
    rows = sorted(s["controls"], key=lambda r: r.get("transits_observed", 0))
    fig, ax = plt.subplots(figsize=(8, 6.4), dpi=130)
    for i, r in enumerate(rows):
        ax.barh(i, r.get("transits_observed", 0), color=COLORS[r["recovered_by"]], height=0.7)
    ax.set_yticks(range(len(rows)), [r["pl_name"] for r in rows], fontsize=8)
    ax.set_xlabel("Transits that fell inside the telescope's observing windows")
    ax.set_title(f"Blind test on 20 known planets: {s['recovered']}/{s['total']} recovered", fontsize=11)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=COLORS[k], label=LABELS[k]) for k in COLORS],
              loc="lower right", fontsize=8, frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(png_path)


if __name__ == "__main__":
    main(*sys.argv[1:3])
