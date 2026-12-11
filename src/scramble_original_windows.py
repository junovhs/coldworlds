"""Trace three scrambled events back to the original Kepler time line."""
from pathlib import Path
from hashlib import sha256
import argparse
import json
import numpy as np
from src.blind_search import read_manifest_target


def originals(path):
    raw = path.read_bytes()
    receipt = json.loads(raw)
    kic = receipt["archive_id"]
    # Anchor on the highest-SDE peak used by the pilot diagnosis.
    peak = receipt["periodic"]["peaks"][0]
    centers = [w["epoch"] for w in peak["windows"] if w["cadences"] > 0]
    duration = peak["duration_days"]
    year = receipt["year_length_days"]
    remap = {int(k): v for k, v in receipt["year_block_old_to_new"].items()}
    rows = []
    for key, lc in read_manifest_target("Kepler", kic, {}):
        q = int(lc.meta["QUARTER"])
        if int(lc.meta["TARGETID"]) != kic or lc.time.format != "bkjd":
            raise ValueError("Kepler identity or time system mismatch")
        if q // 4 not in remap:
            continue
        times = np.asarray(lc.time.value, float)
        for idx, center in enumerate(centers):
            original = center - (remap[q//4] - q//4) * year
            near = np.isfinite(times) & (abs(times-original) <= 3*duration)
            if not np.any(near & (abs(times-original) <= duration/2)):
                continue
            row = {"event": idx+1, "scrambled_epoch": center, "original_epoch_bkjd": original,
                   "quarter": q, "channel": int(lc.meta["CHANNEL"]), "source": key,
                   "delta_days": (times[near]-original).tolist(), "flux": {}}
            d = times[near] - original
            for col in ("pdcsap_flux", "sap_flux"):
                f = np.asarray(lc[col].value, float)[near]
                valid = np.isfinite(f) & (f > 0)
                inside = valid & (abs(d) < duration/2)
                left = valid & (d < -duration)
                right = valid & (d > duration)
                if int(inside.sum()) < 3 or int((left | right).sum()) < 3:
                    raise ValueError(f"Original event {idx+1} lacks measurable data in {col}")
                # Interpolate between baselines to avoid mistaking a slow drift for a dip.
                sides = [m for m in (left,right) if m.sum() >= 3]
                if not sides:
                    raise ValueError("No usable local sideband")
                model = np.interp(d, [np.median(d[m]) for m in sides],
                                  [np.median(f[m]) for m in sides])
                rel = f / model
                row["flux"][col] = {"relative": [float(v) if y else None for v,y in zip(rel,valid)],
                     "in_cadences": int(inside.sum()),
                     "baseline_cadences_before": int(left.sum()), "baseline_cadences_after": int(right.sum()),
                     "depth_ppm": float((1 - np.median(rel[inside]))*1e6),
                     "oot_mad_ppm": float(np.median(abs(rel[left|right]-1))*1e6)}
            rows.append(row)
    if sorted(r["event"] for r in rows) != list(range(1,len(centers)+1)):
        raise ValueError("Scramble windows do not map uniquely to original data")
    return {"kic": kic, "pilot_receipt_sha256": sha256(raw).hexdigest(),
            "archived_quality_mask": "Lightkurve default", "duration_days": duration,
            "scrambled_period_days": peak["period_days"],
            "windows":sorted(rows,key=lambda r:r["event"]),
            "classification": "Unresolved; an artifact or eclipse is not ruled out by aperture photometry"}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("receipt",type=Path)
    a=p.parse_args()
    print(json.dumps(originals(a.receipt),indent=2,allow_nan=False))
