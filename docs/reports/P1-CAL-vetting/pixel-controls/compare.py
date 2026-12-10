"""Summarize bracketed raw aperture changes; no centroid or verdict."""
import gzip
import hashlib
import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

src, dest, chart = map(Path, sys.argv[1:])
ids = (4813563, 12734905, 3117123, 8331644)
seal = json.loads((dest.parent.parent / "P1-CAL/sealed.json").read_bytes())
rows = []
fig, ax = plt.subplots(2, 2, figsize=(10, 7), sharex=True, sharey=True,
                       layout="constrained")
fig.suptitle("A known planet gives the pixel check a reference")
for i, kic in enumerate(ids):
    raw = (src / f"{kic}.json").read_bytes()
    data = json.loads(raw)
    assert data["kic"] == kic
    assert data["receipt_sha256"] == seal["receipts"][f"{kic}.json"]
    with (dest / f"{kic}.json.gz").open("wb") as handle:
        with gzip.GzipFile(filename="", fileobj=handle, mode="wb", mtime=0) as gz:
            gz.write(raw)
    events = []
    for obs in data["observations"]:
        stamp = obs["difference_image"]
        if stamp["status"] != "descriptive_only":
            continue
        base, loss, drift = (np.array(stamp[k], dtype=float) for k in
                             ("baseline_electrons_per_s", "difference_electrons_per_s",
                              "baseline_drift_electrons_per_s"))
        good = np.array(stamp["pipeline_aperture"]) & np.isfinite(base + loss + drift)
        if not good.any() or base[good].sum() <= 0:
            continue
        norm = 1e6/base[good].sum()
        events.append({"quarter": obs["quarter"], "bkjd": obs["epoch_bkjd"],
                       "loss_ppm": float(norm * loss[good].sum()),
                       "drift_ppm": float(norm * drift[good].sum()),
                       "pixels": int(good.sum())})
    rows.append({"kic": kic, "requested": len(data["requested_windows"]), "events": events,
                 "period_days": data["period_days"], "raw_sha256": hashlib.sha256(raw).hexdigest()})
    t = ax.flat[i]
    t.scatter([abs(e["drift_ppm"]) for e in events], [e["loss_ppm"] for e in events],
              color="#216e6f" if i == 0 else "#b55e17", s=34, alpha=.85)
    t.axhline(0, linewidth=1, color="0.5")
    t.grid(alpha=.2)
    t.set_title("Kepler-1026 b · known planet" if i == 0 else f"KIC {kic} · unvetted signal")
    t.set_xscale("symlog", linthresh=100)
    t.set_yscale("symlog", linthresh=100)
fig.supxlabel("Absolute before-to-after change outside the event (ppm)")
fig.supylabel("Raw light lost during the event (ppm)")
fig.savefig(chart, dpi=150)
(dest / "summary.json").write_text(json.dumps(rows, indent=2, allow_nan=False) + "\n")
for row in rows:
    events = row["events"]
    print(row["kic"], len(events), row["requested"],
          sum(e["loss_ppm"] > 0 for e in events),
          sum(e["loss_ppm"] > abs(e["drift_ppm"]) for e in events))
