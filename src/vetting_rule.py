"""VET-06: the vetting v1 decision rule, its tuner (tuning half only) and the one-shot held-out test.

A row is one DEC-14-passing peak from src.vetting_tune.collect, plus same-channel results merged in as
`nbr_max_hit_fraction` (src.vetting_neighbours.coincidence). At most 5 metrics (Science Q1), each with one
threshold; a threshold of None switches that metric off:

  nbr     veto if nbr_max_hit_fraction >= t        same-channel coincidence (rank 1)
  edge    veto if frac_within_1.5d >= t            per-event distance to gaps and quarter edges (rank 2)
  late    veto if pass >= 2, 300-700 d, sde < t    higher SDE on later passes (Science rule 2)
  arc     veto if outside 335-410 d, arc <= t      Kepler-year phase, outside the zone only (rank 5)
  detrend veto if detrend_depth_ratio < t          detrending robustness (rank 3; None until measured)
  dur     veto if duration_ratio < t               fitted duration / central-transit duration of a Sun-like
                                                   star at that period (VET-13; systematics sit at TLS's
                                                   short-duration floor, real planets rarely below 0.4)
  sec     veto if sec_snr >= t                     secondary eclipse over phase 0.2-0.8, calibrated on the
                                                   star's own phase scan (VET-14, src.vetting_eb)
  vshape  veto if dchi2_v <= -t                    V-shaped primary: a V fits better than a flat bottom by
                                                   t in chi2 (VET-14, src.vetting_eb)
  cent    veto if centroid_sigma >= t              in-transit flux-weighted centroid shift, combined per
                                                   Kepler season (VET-17, src.vetting_centroid_offset; plain
                                                   stars only: injections and nulls carry no pixel signal)
  dio     veto if dio_sigma >= t                   difference-image source offset from the out-of-transit
                                                   image, Kepler PRF fits, combined on the sky over >= 3
                                                   quarters (VET-18, src.vetting_dio; plain stars only)

Physical vetoes (not thresholds, so not among the 5; switched on with th["size"] = True):
  size    veto if size_veto                        implied companion radius at the host's lower 1-sigma
                                                   radius exceeds 2 R_Jup (VET-15, src.vetting_size)

At most MAX_ACTIVE (5) metrics may be switched on at once (Science Q1: at most 5 thresholds).

Main-list tier (DEC-25, fixed, not a threshold, not among the 5): a peak that survives the vetoes goes to the
main list only if N_good >= MAIN_MIN_GOOD (4), where N_good is the number of transits with data that each carry
their share under DEC-14 (src.transit_consistency.consistency). N_good = 3 goes to the low-reliability list at
any period 30-730 d. Rows must carry `n_good` (src.vetting_v1.features adds it); a row without it is refused.

Inside the Kepler-year zone (335-410 d) the phase flag never vetoes. A zone peak that survives the vetoes
goes to the main list only with extra evidence: the same-channel test actually ran and passed, and no event
lies within 1.5 d of a data edge. Otherwise it goes to the low-reliability list (Science Q1). Season depth
agreement is not yet measured; when it is, it joins that evidence test.

The tuner sees tune rows only. The held-out evaluation writes a receipt once and refuses to run again, so
the held-out half cannot be used to retune (Science: "retune only on fresh nulls").
"""
import hashlib
import itertools
import json
from pathlib import Path

from src.vetting_v1 import YEAR_ZONE, in_band

METRICS = ("nbr", "edge", "late", "arc", "detrend", "dur", "sec", "vshape", "cent", "dio")
MAX_ACTIVE = 5
EDGE_KEY = "frac_within_1.5d"
MAIN_MIN_GOOD = 4            # DEC-25: main list needs N_good >= 4 (fixed by Claude Science, never tuned)
MAX_INJ_LOSS = 0.05          # R5: at most 5% of recovered injections rejected
MIN_FP_REJECT = 0.90         # R5: at least 90% of known false positives rejected


def vetoes(row, th):
    """Names of the metrics that veto this row under thresholds th."""
    out = []
    v = row.get("nbr_max_hit_fraction")
    if th.get("nbr") is not None and v is not None and v >= th["nbr"]:
        out.append("nbr")
    v = row.get(EDGE_KEY)
    if th.get("edge") is not None and v is not None and v >= th["edge"]:
        out.append("edge")
    if (th.get("late") is not None and row["pass_number"] >= 2 and in_band(row["period_days"])
            and row["sde"] < th["late"]):
        out.append("late")
    in_zone = YEAR_ZONE[0] <= row["period_days"] <= YEAR_ZONE[1]
    if th.get("arc") is not None and not in_zone and row["n_events"] >= 2 and row["year_phase_arc"] <= th["arc"]:
        out.append("arc")
    v = row.get("detrend_depth_ratio")
    if th.get("detrend") is not None and v is not None and v < th["detrend"]:
        out.append("detrend")
    v = row.get("duration_ratio")
    if th.get("dur") is not None and v is not None and v < th["dur"]:
        out.append("dur")
    v = row.get("sec_snr")
    if th.get("sec") is not None and v is not None and v >= th["sec"]:
        out.append("sec")
    v = row.get("dchi2_v")
    if th.get("vshape") is not None and v is not None and v <= -th["vshape"]:
        out.append("vshape")
    v = row.get("centroid_sigma")
    if th.get("cent") is not None and v is not None and v >= th["cent"]:
        out.append("cent")
    v = row.get("dio_sigma")
    if th.get("dio") is not None and v is not None and v >= th["dio"]:
        out.append("dio")
    if th.get("size") and row.get("size_veto") is True:
        out.append("size")
    return out


def decide(row, th):
    """'veto', 'low' (low-reliability list) or 'main'."""
    if vetoes(row, th):
        return "veto"
    if "n_good" not in row:
        raise KeyError("row has no n_good; build rows with src.vetting_v1.features (DEC-25 tier)")
    if row["n_good"] < MAIN_MIN_GOOD:
        return "low"
    if YEAR_ZONE[0] <= row["period_days"] <= YEAR_ZONE[1]:
        nbr_ok = row.get("nbr_max_hit_fraction") is not None
        edge_ok = row.get("min_edge_days") is not None and row["min_edge_days"] >= 1.5
        if not (nbr_ok and edge_ok):
            return "low"
    return "main"


def stats(rows, th, null_curves):
    """Survivors and losses for one side. null_curves: null light curves on that side (the denominator,
    including curves with no passing peak). Survivors are counted per star, not per peak."""
    out = {"null_curves": null_curves}
    for lab in ("null", "inj_recovered", "known", "fp"):
        rs = [r for r in rows if r["label"] == lab]
        d = [decide(r, th) for r in rs]
        out[lab] = {"n": len(rs), "veto": d.count("veto"), "low": d.count("low"), "main": d.count("main")}
    # DEC-25: peaks marked mirrored astrophysics (src.null_accounting) are not noise and leave the null counts
    nulls = [r for r in rows if r["label"] == "null" and not r.get("mirrored_astrophysics")]
    out["null_mirrored_peaks"] = sum(1 for r in rows if r["label"] == "null" and r.get("mirrored_astrophysics"))
    for lst in ("main", "low"):
        keep = {(r["kind"], r["kic"]) for r in nulls if decide(r, th) == lst}
        band = {(r["kind"], r["kic"]) for r in nulls if decide(r, th) == lst and in_band(r["period_days"])}
        out[f"null_{lst}_stars"] = len(keep)
        out[f"null_{lst}_stars_300_700"] = len(band)
    inj = out["inj_recovered"]
    out["inj_loss"] = inj["veto"] / inj["n"] if inj["n"] else None
    fp = out["fp"]
    out["fp_reject"] = fp["veto"] / fp["n"] if fp["n"] else None
    kn = out["known"]
    out["known_loss"] = kn["veto"] / kn["n"] if kn["n"] else None
    nl = out["null"]
    out["null_kill"] = nl["veto"] / nl["n"] if nl["n"] else None
    out["null_main_rate"] = out["null_main_stars"] / null_curves if null_curves else None
    return out


def default_grid(rows):
    """Candidate thresholds per metric, None (off) always included. Kept small: the grid is the only
    freedom the tuner has, and it is recorded with the frozen rule."""
    has = lambda k: any(r.get(k) is not None for r in rows)
    return {"nbr": [None, 0.25, 0.375, 0.5, 0.75] if has("nbr_max_hit_fraction") else [None],
            "edge": [None, 0.34, 0.5, 0.67, 1.0] if has(EDGE_KEY) else [None],
            "late": [None, 13.0, 14.0, 15.0, 16.0, 18.0],
            "arc": [None, 0.05, 0.1, 0.15, 0.25],
            "detrend": [None, 0.3, 0.5, 0.7] if has("detrend_depth_ratio") else [None],
            "dur": [None, 0.3, 0.35, 0.4] if has("duration_ratio") else [None],
            "sec": [None, 10.0, 20.0, 50.0, 100.0] if has("sec_snr") else [None],
            "vshape": [None, 25.0, 100.0, 400.0] if has("dchi2_v") else [None],
            "cent": [None, 3.0, 5.0, 10.0, 20.0] if has("centroid_sigma") else [None],
            "dio": [None, 3.0, 4.0, 5.0] if has("dio_sigma") else [None]}


def tune(rows, null_curves, grid=None, max_inj_loss=MAX_INJ_LOSS):
    """Choose thresholds on tune rows only: fewest main-list null stars with injection loss <= max_inj_loss
    and confirmed-planet loss <= max_inj_loss, at most MAX_ACTIVE metrics on; ties go to lower injection
    loss, then fewer low-list nulls, then more false positives rejected, then
    fewer metrics switched on."""
    if any(r["side"] != "tune" for r in rows):
        raise ValueError("tune() was given held-out rows")
    grid = grid or default_grid(rows)
    physical = {"size": True} if any(r.get("size_veto") is not None for r in rows) else {}
    best = None
    for combo in itertools.product(*(grid.get(m, [None]) for m in METRICS)):
        if sum(v is not None for v in combo) > MAX_ACTIVE:
            continue
        th = {**dict(zip(METRICS, combo)), **physical}
        s = stats(rows, th, null_curves)
        if s["inj_loss"] is not None and s["inj_loss"] > max_inj_loss:
            continue
        if s["known_loss"] is not None and s["known_loss"] > max_inj_loss:
            continue
        key = (s["null_main_stars"], s["inj_loss"] or 0.0, s["null_low_stars"], -(s["fp_reject"] or 0.0),
               sum(v is not None for v in combo))
        if best is None or key < best[0]:
            best = (key, th, s)
    if best is None:
        raise ValueError("no threshold set keeps injection loss within budget")
    return {"thresholds": best[1], "tune_stats": best[2], "grid": grid, "max_inj_loss": max_inj_loss}


def table_sha(rows):
    return hashlib.sha256(json.dumps(rows, sort_keys=True, default=str).encode()).hexdigest()


def freeze(tuned, tune_rows, path):
    """Write the frozen rule. Never overwrites: a new rule is a new numbered file and a new DEC."""
    path = Path(path)
    if path.exists():
        raise FileExistsError(f"{path} exists; frozen rules are never rewritten")
    doc = {**tuned, "tune_table_sha256": table_sha(tune_rows), "n_tune_rows": len(tune_rows)}
    path.write_text(json.dumps(doc, indent=2, sort_keys=True) + "\n")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def evaluate_holdout(frozen_path, hold_rows, null_curves, receipt_path):
    """The one look at the held-out half. Refuses if a receipt already exists or a tune row slipped in."""
    receipt_path = Path(receipt_path)
    if receipt_path.exists():
        raise FileExistsError(f"held-out half already evaluated: {receipt_path}")
    if any(r["side"] != "hold" for r in hold_rows):
        raise ValueError("evaluate_holdout() was given tune rows")
    frozen = Path(frozen_path)
    th = json.loads(frozen.read_text())["thresholds"]
    s = stats(hold_rows, th, null_curves)
    s["passes_r5"] = (s["inj_loss"] is not None and s["inj_loss"] <= MAX_INJ_LOSS
                      and s["fp_reject"] is not None and s["fp_reject"] >= MIN_FP_REJECT)
    doc = {"frozen_rule": str(frozen), "frozen_rule_sha256": hashlib.sha256(frozen.read_bytes()).hexdigest(),
           "hold_table_sha256": table_sha(hold_rows), "stats": s}
    receipt_path.write_text(json.dumps(doc, indent=2, sort_keys=True) + "\n")
    return doc
