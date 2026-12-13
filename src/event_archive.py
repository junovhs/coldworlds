"""HOSTS-07 (CW-EO-001 §5): the unexplained-event archive, v0.

One JSON record per searched star: every search hypothesis (each TLS pass's peak, with its rule outcome and
queue) and every transit window it predicts, kept in four distinct states that are never merged (§5.1):

  predicted window   the hypothesis says a transit falls here; nothing was measured (receipt-only build)
  gap                measured from the flux: too little data in the window to say anything
  weak measurement   measured: coverage is adequate but |SNR| < MEASURED_SNR (signed; kept, never dropped)
  measured event     measured: a dip (or, for brightenings, a rise: SNR <= -MEASURED_SNR) with a fitted
                     mid-time and uncertainty found in the flux itself

A predicted window with cadences is never an observed transit by definition: without a flux measurement it
stays "predicted window", whatever its cadence count. Measurements use src.alias_engine.Local (box depth over
a timing grid, noise from same-width box means in the surrounding data, so red noise counts).

Queues (§5.2): A = passes DEC-14 with N_good >= 4; B = passes with N_good = 3; C = a hypothesis with exactly two
windows with data (pair preserved; systematic pairing needs its own approved experiment); otherwise "below rule".

Provenance per record: source receipt path and sha256, product keys, time standard (BKJD, BJD - 2454833),
detrending window, archive version. Product file checksums aren't in the receipts, so `product_sha256` stays
null until the products are re-streamed (stated, not invented). Scrambled-null windows carry both the searched
(shifted) time and the original detector time (src.vetting_v1.to_original_times).

  python -m src.event_archive build KIND KIC [--run docs/reports/CAL-V/run] [--measure] [--out DIR]
"""
import hashlib
import json
import math
from pathlib import Path

import numpy as np

ARCHIVE_VERSION = "event-archive v0 (HOSTS-07, 2026-12-13)"
MEASURED_SNR = 3.0
TIME_STANDARD = "BKJD (BJD_TDB - 2454833)"


def queue_of(passes_rule, n_good, n_windows_with_data):
    if passes_rule and n_good >= 4:
        return "A"
    if passes_rule and n_good == 3:
        return "B"
    if n_windows_with_data == 2:
        return "C"
    return "below rule"


def _segment(receipt, t_orig):
    for s in receipt.get("segment_context") or []:
        if s["t_start"] - 0.5 <= t_orig <= s["t_end"] + 0.5:
            return {k: s.get(k) for k in ("quarter", "season", "channel", "module", "output", "key")}
    return None


def measure_window(t, f, centre, duration, tol):
    """State, signed depth, SNR and fitted mid-time for one window (Local box measurements)."""
    from src.alias_engine import BIN_DAYS, Local
    loc = Local(t, f, centre, duration, max(tol, duration))
    if loc.sig is None or loc.depth(centre) is None:
        return {"state": "gap"}
    half = max(tol, duration)          # fit where the dip is, not only inside the hypothesis' timing tolerance
    grid = np.arange(centre - half, centre + half + 1e-9, max(duration / 16, BIN_DAYS))
    ds = [(c, loc.depth(c)) for c in grid]
    ds = [(c, d) for c, d in ds if d is not None]
    cs, dd = np.array([c for c, _ in ds]), np.array([d for _, d in ds])
    at = float(loc.depth(centre))
    i = int(np.argmax(np.abs(dd)))
    snr_best = float(dd[i] / loc.sig)
    out = {"depth_at_prediction": at, "snr_at_prediction": at / loc.sig, "noise_box": loc.sig,
           "coverage_points": int((np.abs(loc.t - centre) <= duration / 2).sum()),
           "expected_points": round(duration / BIN_DAYS, 1)}
    if abs(snr_best) >= MEASURED_SNR:
        # mid-time uncertainty: half-width of the offsets whose depth is within one noise unit of the best
        near = cs[np.abs(dd - dd[i]) <= loc.sig]
        out.update(state="measured event", sign="dip" if snr_best > 0 else "brightening",
                   measured_mid=float(cs[i]), offset_from_prediction=float(cs[i] - centre),
                   within_timing_tolerance=bool(abs(cs[i] - centre) <= tol),
                   fit_at_window_edge=bool(i in (0, len(cs) - 1)), measured_mid_err=float(max((near.max() - near.min()) / 2,
                                                                         BIN_DAYS / 2)),
                   depth=float(dd[i]), depth_err=float(loc.sig), snr=snr_best)
    else:
        out.update(state="weak measurement", depth=at, depth_err=float(loc.sig), snr=at / loc.sig)
    return out


def build(receipt_path, curve=None, window_days=None):
    """Archive record for one receipt; curve = (t, f) of the searched curve to measure windows, else receipt-only."""
    from src.transit_consistency import consistency, passes
    from src.vetting_v1 import to_original_times
    raw = Path(receipt_path).read_bytes()
    rec = json.loads(raw)
    kind, kic = rec.get("kind"), int(rec["archive_id"])
    if curve is not None:
        t, f = (np.asarray(x, float) for x in curve)
        o = np.argsort(t)
        t, f = t[o], f[o]
    hyps = []
    for pk in (rec.get("periodic") or {}).get("peaks", []):
        it = int(pk["iteration"])
        dur = float(pk["duration_days"])
        tol = 0.25 * dur + 0.1
        wins = pk.get("windows") or []
        with_data = sum(1 for w in wins if w.get("cadences", 0) > 0)
        ok = bool(passes(pk))
        n_good = int(consistency(pk)["good"]) if wins else 0
        hyp_id = f"{kind}-{kic}-p{it}"
        windows = []
        for j, w in enumerate(wins):
            t_search = float(w["epoch"])
            t_orig = to_original_times(rec, [t_search])[0]
            row = {"window_id": f"{hyp_id}-w{j}", "predicted_mid_search_time": t_search,
                   "predicted_mid_original_time": t_orig, "receipt_cadences": int(w.get("cadences", 0)),
                   "detector": _segment(rec, t_orig)}
            if curve is None:
                row["state"] = "predicted window"
            else:
                row.update(measure_window(t, f, t_search, dur, tol))
            windows.append(row)
        hyps.append({"hypothesis_id": hyp_id, "search_pass": it + 1, "period_days": float(pk["period_days"]),
                     "epoch": float(pk["epoch"]), "duration_days": dur, "sde": float(pk["sde"]),
                     "passes_dec14": ok, "n_good": n_good, "windows_with_data": with_data,
                     "queue": queue_of(ok, n_good, with_data),
                     "disposition": "search signal (no planetary claim)" if ok else "below the periodic rule",
                     "disposition_reason": "DEC-14 rule outcome at search stage; no vetting applied in v0",
                     "windows": windows})
    return {"archive_version": ARCHIVE_VERSION, "kic": kic, "kind": kind, "time_standard": TIME_STANDARD,
            "source_receipt": str(receipt_path), "receipt_sha256": hashlib.sha256(raw).hexdigest(),
            "detrending_window_days": window_days if window_days is not None else rec.get("wotan_window_days", 3.0),
            "transform": rec.get("transform"), "injection": rec.get("injection"),
            "products": [{"key": s.get("key"), "quarter": s.get("quarter"), "product_sha256": None}
                         for s in rec.get("segment_context") or []],
            "measured": curve is not None, "hypotheses": hyps}


def searched_curve(kind, receipt):
    """The flattened curve the search saw (CAL-V settings), rebuilt by streaming the products again."""
    kic = int(receipt["archive_id"])
    if kind == "inject":
        from src.calv_mes import searched_curve as injected
        return injected(kic, receipt["injection"])
    if kind == "plain":
        from src.vetting_eb import searched_curve as plain
        return plain(kic)
    if kind in ("reflect", "scramble"):
        from src.null_w1 import transformed_curve
        return transformed_curve(kic, kind)
    raise ValueError(kind)


def dumps(record):
    """Canonical JSON (sorted keys, floats rounded to 1e-9) so a rebuild is byte-identical."""
    def r(x):
        if isinstance(x, float):
            return None if not math.isfinite(x) else round(x, 9)
        if isinstance(x, dict):
            return {k: r(v) for k, v in x.items()}
        if isinstance(x, list):
            return [r(v) for v in x]
        return x
    return json.dumps(r(record), sort_keys=True, indent=1) + "\n"


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["build"])
    ap.add_argument("kind")
    ap.add_argument("kic", type=int)
    ap.add_argument("--run", default="docs/reports/CAL-V/run")
    ap.add_argument("--measure", action="store_true", help="stream the products and measure every window")
    ap.add_argument("--out", default="docs/reports/HOSTS-07/archive")
    a = ap.parse_args(argv)
    path = Path(a.run, a.kind, f"{a.kic}.json")
    rec = json.loads(path.read_text())
    curve = searched_curve(a.kind, rec) if a.measure else None
    out = Path(a.out, f"{a.kind}-{a.kic}.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(dumps(build(path, curve, window_days=3.0)))
    print(out)


if __name__ == "__main__":
    main()
