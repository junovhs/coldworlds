"""Plot Kepler event differences alongside the local reference drift."""
import json
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import SymLogNorm

data = json.load(open(sys.argv[1]))
rows = [o for o in data["observations"] if
        o["difference_image"]["status"] == "descriptive_only"]
fig, ax = plt.subplots(len(rows), 2, figsize=(8, 10), layout="constrained")
fig.suptitle("Where did the light change?  |  Kepler 4358823",
             fontsize=16, fontweight="bold")
norm = SymLogNorm(linthresh=2, vmin=-400, vmax=400)
for i, o in enumerate(rows):
    stamp = o["difference_image"]
    b = np.array(stamp["baseline_electrons_per_s"], float)
    y, x = np.unravel_index(np.nanargmax(b), b.shape)
    for j, key in enumerate(("difference", "baseline_drift")):
        sub = ax[i, j]
        image = sub.imshow(np.array(stamp[key+"_electrons_per_s"], float),
                           origin="lower", cmap="BrBG_r", norm=norm)
        sub.scatter(x, y, marker="+", color="black", s=70)
        sub.set_xticks([]); sub.set_yticks([])
    ax[i, 0].set_ylabel(f"Q{o['quarter']} · {o['kind']}", fontsize=10)
ax[0, 0].set_title("In-window dimming\n(reference minus event)")
ax[0, 1].set_title("Before-to-after drift\n(after minus before)")
bar = fig.colorbar(image, ax=ax, shrink=.7)
bar.set_label("Change in electron count rate (e⁻/s, symmetric log)")
ax[-1, 0].set_xlabel("+ brightest reference pixel")
ax[-1, 1].set_xlabel("Quarters use different camera orientations")
fig.savefig(sys.argv[2], dpi=160)
