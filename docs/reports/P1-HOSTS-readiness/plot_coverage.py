"""Plot the number of observing quarters listed for each catalogue host."""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

data = json.loads(Path(sys.argv[1]).read_bytes())
counts = {int(k): v for k, v in data["coverage_histogram"].items()}
limit = data["min_long_cadence_quarters"]
x = list(range(1, max(counts)+1))
fig, ax = plt.subplots(figsize=(9, 4.3), layout="constrained")
ax.bar(x, [counts.get(q, 0) for q in x], color=["#a65236" if q < limit else "#117b78" for q in x])
ax.axvline(limit-.5, color="#323b47", linestyle="--", linewidth=1)
ax.set_xticks(x)
ax.set_ylim(bottom=0)
ax.set_xlabel("Distinct Kepler observing quarters listed in the archive")
ax.set_ylabel("Stars")
ax.set_title("Which known Kepler hosts have a long enough record?")
ax.spines[["right", "top"]].set_visible(False)
ax.annotate("Minimum: 8 quarters (78 below)", xy=(limit-.35, ax.get_ylim()[1]*.88), fontsize=10)
fig.savefig(sys.argv[2], dpi=155)
