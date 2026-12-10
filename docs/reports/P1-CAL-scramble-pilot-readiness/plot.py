"""Draw the selected pilot's archive product coverage, not the usable data."""
import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

data = json.loads(Path(sys.argv[1]).read_text())
rows = data["selected_archive_metadata"]
mask = np.array([[q in row["product_quarters"] for q in range(18)] for row in rows])
fig, ax = plt.subplots(figsize=(10, 6))
fig.subplots_adjust(left=.085, right=.98, bottom=.14, top=.91)
ax.imshow(mask, cmap=matplotlib.colors.ListedColormap(["#e8edf4", "#206981"]),
          vmin=0, vmax=1, interpolation="nearest", aspect="auto")
for x in [3.5, 7.5, 11.5, 15.5]:
    ax.axvline(x, color="white", lw=2)
ax.set_title("32 fresh stars for a second noise check", loc="left", fontsize=17, fontweight="bold")
ax.set_xlabel("Kepler observing quarter  •  teal = archived product; pale = no product")
ax.set_ylabel("32 pilot stars (frozen order)")
ax.set_xticks(range(18))
ax.set_yticks([0, 7, 15, 23, 31], [1, 8, 16, 24, 32])
fig.text(.5, .025, "Archive inventory only. The search hasn't run, and usable measurements aren't verified.",
         ha="center", fontsize=9, color="#39465a")
fig.savefig(sys.argv[2], dpi=135)
