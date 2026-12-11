"""VET-06: assemble the labelled peak table that vetting v1 is tuned and tested on.

Each row is one DEC-14-passing peak:
  null           any passing peak in a reflected or scrambled receipt (every one is false by construction)
  inj_recovered  the passing peak matching the planted period within 1% (R2's recovery definition)
  known          the passing peak matching a confirmed KOI period on that host within 1% (R1)
  fp             the passing peak matching a false-positive KOI period on that host within 1% (R5)
Stars are split into tune/hold by a fixed hash, so all of a star's rows (both nulls, its injection) fall on
the same side (Science Q1: split by star, never by peak). Thresholds may be chosen on "tune" rows only.
"""
import csv
import hashlib
import json
from pathlib import Path

from src.transit_consistency import passes
from src.vetting_v1 import features

SPLIT_SEED = "coldworlds-calv-split-v1"


def side(kic):
    return "tune" if hashlib.sha256(f"{SPLIT_SEED}:{kic}".encode()).digest()[0] % 2 == 0 else "hold"


def koi_periods(csv_path):
    out = {}
    for r in csv.DictReader(open(csv_path)):
        lab = "known" if r["koi_disposition"] == "CONFIRMED" else "fp"
        out.setdefault(int(r["kepid"]), []).append((lab, float(r["koi_period"]), r["kepoi_name"]))
    return out


def _match(p, q, tol=0.01):
    return abs(p / q - 1) <= tol


def rows_for(kind, receipt, kois):
    kic = int(receipt["archive_id"])
    out = []
    for peak in receipt["periodic"]["peaks"]:
        if not passes(peak):
            continue
        label, ref = None, None
        if kind in ("reflect", "scramble"):
            label = "null"
        elif kind == "inject":
            if _match(peak["period_days"], receipt["injection"]["period_days"]):
                label, ref = "inj_recovered", receipt["injection"]["target_snr"]
        elif kind == "plain":
            for lab, period, name in kois.get(kic, []):
                if _match(peak["period_days"], period):
                    label, ref = lab, name
                    break
        if label:
            out.append({"kic": kic, "kind": kind, "label": label, "side": side(kic), "ref": ref,
                        **features(receipt, peak)})
    return out


def collect(run_dir, koi_csv, extra_nulls=()):
    """extra_nulls: (kind, receipts_dir, context_dir) for pre-CAL-V null receipts with backfilled context."""
    kois = koi_periods(koi_csv)
    rows = []
    for kind in ("reflect", "scramble", "inject", "plain"):
        for p in sorted((Path(run_dir) / kind).glob("*.json")):
            r = json.loads(p.read_text())
            if r.get("status") == "ok":
                rows += rows_for(kind, r, kois)
    for kind, rdir, cdir in extra_nulls:
        for p in sorted(Path(rdir).glob("[0-9]*.json")):
            r = json.loads(p.read_text())
            ctx = Path(cdir) / f"{p.stem}.context.json"
            if ctx.exists():
                r["segment_context"] = json.loads(ctx.read_text())["segment_context"]
            rows += rows_for(kind, r, kois)
    return rows
