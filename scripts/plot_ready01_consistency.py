"""Plot READY-01: SDE against consistent-transit count, flipped noise vs injected planets."""
import glob, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from src.transit_consistency import consistency, passes, MIN_SDE, MIN_GOOD_TRANSITS

rep = Path("docs/reports/READY-01")
noise = [json.loads(Path(f).read_text())["periodic"]["peaks"][0] for f in sorted(glob.glob(str(rep / "inverted-extension/*.json")))]
noise += [t["periodic"]["peaks"][0] for t in json.loads((rep / "inverted-smoke-results.json").read_text())["trials"]]
inj = []
for e in json.loads((rep / "consistency-inputs.json").read_text())["injections"]:
    P = e["injected"]["period_days"]
    inj += [p for p in e["peaks"] if abs(p["period_days"] / P - 1) < 0.01][:1]

fig, ax = plt.subplots(figsize=(7.5, 4.6), dpi=150)
for peaks, color, marker, label in ((noise, "#b8322a", "x", f"Flipped records (pure noise), {len(noise)}"),
                                    (inj, "#1f4e8c", "o", f"Planted planets the search found, {len(inj)}")):
    ax.scatter([min(consistency(p)["good"], 40) for p in peaks], [p["sde"] for p in peaks],
               c=color, marker=marker, s=34, label=label, alpha=.85)
ax.axhline(7, color="#888", ls=":", lw=1); ax.text(30, 7.6, "old cutoff (7)", color="#666", fontsize=8)
ax.add_patch(plt.Rectangle((MIN_GOOD_TRANSITS - .5, MIN_SDE), 45, 400, color="#1f4e8c", alpha=.07, lw=0))
ax.text(14, 15, "new rule: strong score AND\n3+ dips that each pull their weight", color="#1f4e8c", fontsize=8)
ax.set_yscale("log"); ax.set_ylim(5, 250); ax.set_xlim(-.5, 41)
ax.set_xlabel("Dips that each carry their share of the signal")
ax.set_ylabel("Search score (SDE, log scale)")
kept = sum(passes(p) for p in inj); fooled = sum(passes(p) for p in noise)
ax.set_title(f"Noise passing: {sum(p['sde'] >= 7 for p in noise)} of {len(noise)} with the old cutoff, {fooled} with the new rule. "
             f"Planted planets kept: {kept} of {len(inj)}", fontsize=8.5)
ax.legend(fontsize=8, loc="upper right", frameon=False)
for s in ("top", "right"): ax.spines[s].set_visible(False)
fig.tight_layout(); fig.savefig("docs/plots/ready01-consistency.png")
print(fooled, kept)
