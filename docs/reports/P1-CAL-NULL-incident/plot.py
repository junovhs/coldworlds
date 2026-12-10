"""Draw the CAL-03 completeness audit, not an estimated false-alarm rate."""
from pathlib import Path
import json
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

data = json.loads(Path(sys.argv[1]).read_bytes())
fig, ax = plt.subplots(figsize=(7, 6), layout="constrained")
for i in range(data["expected"]):
    ax.scatter(i % 16, 15-i//16, marker="s", s=70,
               color="#137e78" if i < data["verified"] else "#b74e30")
ax.set_title("The noise check is missing one result", fontsize=18)
ax.set_axis_off()
ax.set_aspect("equal")
ax.legend(handles=[Patch(color="#137e78", label="255 verified receipts"),
                   Patch(color="#b74e30", label="1 missing after a worker crash")],
          loc="lower center", bbox_to_anchor=(.5,-.02), ncol=2, frameon=False)
fig.savefig(sys.argv[2], dpi=160)
