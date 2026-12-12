"""PIPE-04: mask catalogued Kepler signals (all KOIs, any disposition, any period) before the periodic search.

Without a mask, a host's known inner planets stay in the curve and their harmonics use up TLS passes, and some
even pass DEC-14 (KOI-343: 33.3 d = 7 x its 4.76 d planet, on all 6 passes). The mask drops every cadence within
WIDTH_X_DURATION/2 catalogue durations of each catalogued transit. It is applied to raw cadences in original
detector time (BKJD), before binning, detrending, reflection or year-scrambling, so the real search and both
null families mask exactly the same data.

Entries come from the frozen novelty catalogue (controls/novelty/catalog.json, src.novelty; its rows digest is
recorded in every receipt). Only KOI rows are masked: DR25 TCEs and EB entries are not masked (TCEs include the
false alarms we are measuring; EBs are vetted, not hidden). `keep_names` leaves chosen KOIs in the curve, for
R1 leave-one-out (every other KOI masked, the target planet kept).

Masking is a search change: it needs a numbered bench attempt before use (DEC-02).
"""
import json
from pathlib import Path

import numpy as np

WIDTH_X_DURATION = 2.0
SOURCE = "koi"


def load_entries(catalog_path, kic, keep_names=()):
    """KOI entries for one star: [{name, period, t0, duration_days}] plus the catalogue digest."""
    doc = json.loads(Path(catalog_path).read_text())
    keep = set(keep_names)
    out = []
    for r in doc["rows"]:
        if r["kepid"] != int(kic) or r["source"] != SOURCE:
            continue
        base = r["name"].split(" ")[0]
        if r["name"] in keep or base in keep:
            continue
        if not r.get("period") or not r.get("duration_days") or r.get("t0") is None:
            continue
        out.append({"name": r["name"], "period": float(r["period"]), "t0": float(r["t0"]),
                    "duration_days": float(r["duration_days"])})
    return {"entries": out, "catalog_rows_sha256": doc["rows_sha256"], "width_x_duration": WIDTH_X_DURATION,
            "kept_in_curve": sorted(keep)}


def keep_mask(t, entries, width=WIDTH_X_DURATION):
    """Boolean array: True for cadences outside every masked transit window."""
    t = np.asarray(t, float)
    keep = np.ones(t.shape, bool)
    for e in entries:
        p, half = e["period"], width * e["duration_days"] / 2
        phase = (t - e["t0"] + p / 2) % p - p / 2
        keep &= np.abs(phase) > half
    return keep


class Tally:
    """Counts cadences seen and masked across products, for the receipt."""

    def __init__(self, mask):
        self.mask, self.seen, self.masked = mask, 0, 0

    def apply(self, t, f):
        if not self.mask:
            return t, f
        k = keep_mask(t, self.mask["entries"], self.mask.get("width_x_duration", WIDTH_X_DURATION))
        self.seen += int(t.size)
        self.masked += int(t.size - k.sum())
        return t[k], f[k]

    def receipt(self):
        if not self.mask:
            return None
        return {"source": "controls/novelty/catalog.json KOI rows", "catalog_rows_sha256": self.mask["catalog_rows_sha256"],
                "width_x_duration": self.mask.get("width_x_duration", WIDTH_X_DURATION),
                "masked": [e["name"] for e in self.mask["entries"]], "kept_in_curve": self.mask.get("kept_in_curve", []),
                "cadences_seen": self.seen, "cadences_masked": self.masked,
                "masked_fraction": self.masked / self.seen if self.seen else 0.0}


def bench_keep_map(bench_path, targets_path, catalog_path, rel_tol=0.01):
    """R1 leave-one-out for the blind bench: {archive_id: [KOI names to keep in the curve]}.

    Each Kepler control is matched to the KOI row on its host whose period is within rel_tol of the control's.
    This reads the answer key's periods before the search, a stated departure from the ID-only manifest
    (bench attempt 5). TESS hosts have no KOI rows and get no entry. A Kepler control with no matching KOI
    raises, because masking it would hide the planet being scored."""
    bench = json.loads(Path(bench_path).read_text())
    mapping = json.loads(Path(targets_path).read_text())
    rows = [r for r in json.loads(Path(catalog_path).read_text())["rows"] if r["source"] == SOURCE]
    keep = {}
    for t in mapping["targets"]:
        if t["mission"] != "Kepler":
            continue
        kic = int(t["archive_id"])
        host = [r for r in rows if r["kepid"] == kic and r.get("period")]
        names = []
        for i in t["control_rows"]:
            p = float(bench["controls"][i]["pl_orbper_days"])
            hit = [r["name"] for r in host if abs(r["period"] - p) / p <= rel_tol]
            if not hit:
                raise ValueError(f"No KOI within {rel_tol:.0%} of {bench['controls'][i]['pl_name']} ({p} d) on KIC {kic}")
            names += hit
        keep[str(kic)] = sorted(set(names))
    return keep
