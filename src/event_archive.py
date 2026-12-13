"""HOSTS-10 (CW-EO-001 §5): the unexplained-event archive, v1 (production schema freeze).

One JSON record per searched star: every search hypothesis (each TLS pass's peak, known KOI catalogue
ephemerides, and two-event pairs from isolated-dip search) and every transit window it predicts, kept
in four distinct states that are never merged (§5.1):

  predicted window   the hypothesis says a transit falls here; nothing was measured (receipt-only build)
  gap                measured from the flux: too little data in the window to say anything
  weak measurement   measured: coverage is adequate but |SNR| < MEASURED_SNR (signed; kept, never dropped)
  measured event     measured: a dip (or, for brightenings, a rise: SNR <= -MEASURED_SNR) with a fitted
                     mid-time and uncertainty found in the flux itself

A predicted window with cadences is never an observed transit by definition: without a flux measurement it
stays "predicted window", whatever its cadence count. Measurements use src.alias_engine.Local (box depth over
a timing grid, noise from same-width box means in the surrounding data, so red noise counts).

Queues (§5.2): A = passes DEC-14 with N_good >= 4; B = passes with N_good = 3; C = two-event pair (from a
TLS peak with two windows or an isolated-dip pair, 30-730 d); "catalogue" = known KOI catalogue ephemeris
archived for weak-transit evidence (§5.3); otherwise "below rule".

v0 -> v1 migration (HOSTS-10): adds `schema: "coldworlds.event-archive.v1"`, `source` on every hypothesis
(`"tls_peak" | "catalogue_koi" | "isolated_pair"`), catalogue KOI ephemeris hypotheses, non-null
`product_sha256` when streamed/hashed, and `isolated_pair` queue-C hypotheses. All v0 fields preserved.

  python -m src.event_archive build KIND KIC [--run docs/reports/CAL-V/run] [--measure]
      [--koi-ephem controls/ephemeris/koi-ephem.json] [--hash-products] [--out DIR]
"""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

import numpy as np

SCHEMA = "coldworlds.event-archive.v1"
ARCHIVE_VERSION = "event-archive v1 (HOSTS-10, 2026-12-13)"
MEASURED_SNR = 3.0
TIME_STANDARD = "BKJD (BJD_TDB - 2454833)"
DEFAULT_KOI_DUR_D = 0.35
PAIR_MIN_D, PAIR_MAX_D = 30.0, 730.0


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


def load_koi_ephemerides(path, kic):
    """Load catalogue KOI ephemerides for one KIC from koi-ephem.json or a KOI CSV."""
    p = Path(path)
    if not p.exists():
        return []
    kic = int(kic)
    if p.suffix == ".json":
        rows = json.loads(p.read_text()).get("rows", [])
    else:
        with open(p, encoding="utf-8") as fh:
            rows = list(csv.DictReader(ln for ln in fh if not ln.startswith("#")))
    out = []
    for r in rows:
        if int(r["kepid"]) != kic:
            continue
        per = float(r["koi_period"])
        t0 = float(r["koi_time0bk"])
        dur_h = r.get("koi_duration")
        dur_d = float(dur_h) / 24.0 if dur_h not in (None, "") else DEFAULT_KOI_DUR_D
        out.append({
            "koi_name": r["kepoi_name"],
            "kepler_name": r.get("kepler_name"),
            "koi_disposition": r.get("koi_disposition"),
            "period_days": per,
            "epoch": t0,
            "duration_days": dur_d,
        })
    return sorted(out, key=lambda x: x["koi_name"])


def hash_streamed_products(keys):
    """Stream each archive FITS key via src.archive_stream.open_fits and return {key: sha256}."""
    from src.archive_stream import open_fits
    out = {}
    for k in keys:
        if not k or k in out:
            continue
        with open_fits(k) as buf:
            out[k] = hashlib.sha256(buf.getvalue()).hexdigest()
    return out


def measure_window(t, f, centre, duration, tol):
    """State, signed depth, SNR and fitted mid-time for one window (Local box measurements)."""
    from src.alias_engine import BIN_DAYS, Local
    loc = Local(t, f, centre, duration, max(tol, duration))
    if loc.sig is None or loc.depth(centre) is None:
        return {"state": "gap"}
    half = max(tol, duration)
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
        near = cs[np.abs(dd - dd[i]) <= loc.sig]
        out.update(state="measured event", sign="dip" if snr_best > 0 else "brightening",
                   measured_mid=float(cs[i]), offset_from_prediction=float(cs[i] - centre),
                   within_timing_tolerance=bool(abs(cs[i] - centre) <= tol),
                   fit_at_window_edge=bool(i in (0, len(cs) - 1)),
                   measured_mid_err=float(max((near.max() - near.min()) / 2, BIN_DAYS / 2)),
                   depth=float(dd[i]), depth_err=float(loc.sig), snr=snr_best)
    else:
        out.update(state="weak measurement", depth=at, depth_err=float(loc.sig), snr=at / loc.sig)
    return out


def _predicted_epochs(t0, period, t_min, t_max):
    k0 = math.ceil((t_min - t0) / period)
    k1 = math.floor((t_max - t0) / period)
    return [float(t0 + k * period) for k in range(k0, k1 + 1)]


def _isolated_pair_hypotheses(kind, kic, rec, dips, curve, to_orig):
    """Build queue-C hypotheses from pairs of isolated dips separated by PAIR_MIN_D..PAIR_MAX_D."""
    dips = sorted(dips, key=lambda d: float(d["epoch"]))
    hyps = []
    idx = 0
    for i in range(len(dips)):
        for j in range(i + 1, len(dips)):
            t1, t2 = float(dips[i]["epoch"]), float(dips[j]["epoch"])
            dt = t2 - t1
            if not (PAIR_MIN_D <= dt <= PAIR_MAX_D):
                continue
            dur = float(0.5 * (float(dips[i].get("duration_days", DEFAULT_KOI_DUR_D))
                               + float(dips[j].get("duration_days", DEFAULT_KOI_DUR_D))))
            tol = 0.25 * dur + 0.1
            hyp_id = f"{kind}-{kic}-pair{idx}"
            idx += 1
            windows = []
            for wj, ts in enumerate((t1, t2)):
                t_orig = to_orig(rec, [ts])[0]
                row = {"window_id": f"{hyp_id}-w{wj}", "predicted_mid_search_time": ts,
                       "predicted_mid_original_time": t_orig, "receipt_cadences": None,
                       "detector": _segment(rec, t_orig)}
                if curve is None:
                    row["state"] = "predicted window"
                else:
                    row.update(measure_window(curve[0], curve[1], ts, dur, tol))
                windows.append(row)
            hyps.append({
                "hypothesis_id": hyp_id, "source": "isolated_pair", "search_pass": None,
                "period_days": dt, "epoch": t1, "duration_days": dur, "sde": None,
                "passes_dec14": False, "n_good": 0, "windows_with_data": 2, "queue": "C",
                "disposition": "two-event pair preserved (queue C; no periodic claim)",
                "disposition_reason": "isolated-dip pair preserved per CW-EO-001 §5.2",
                "windows": windows,
            })
    return hyps


def build(receipt_path, curve=None, window_days=None, koi_ephem_path=None,
          product_checksums=None, isolated_dips=None):
    """Archive record for one receipt; curve = (t, f) of the searched curve to measure windows, else receipt-only."""
    from src.transit_consistency import consistency, passes
    from src.vetting_v1 import to_original_times
    raw = Path(receipt_path).read_bytes()
    rec = json.loads(raw)
    kind, kic = rec.get("kind"), int(rec["archive_id"])
    if curve is not None:
        t, f = (np.asarray(x, float) for x in curve)
        o = np.argsort(t)
        curve = (t[o], f[o])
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
                row.update(measure_window(curve[0], curve[1], t_search, dur, tol))
            windows.append(row)
        hyps.append({"hypothesis_id": hyp_id, "source": "tls_peak", "search_pass": it + 1,
                     "period_days": float(pk["period_days"]), "epoch": float(pk["epoch"]),
                     "duration_days": dur, "sde": float(pk["sde"]),
                     "passes_dec14": ok, "n_good": n_good, "windows_with_data": with_data,
                     "queue": queue_of(ok, n_good, with_data),
                     "disposition": "search signal (no planetary claim)" if ok else "below the periodic rule",
                     "disposition_reason": "DEC-14 rule outcome at search stage; no vetting applied in archive",
                     "windows": windows})

    # Catalogue KOI hypotheses (CW-EO-001 §5.3: weak predicted transits of known planets archived as evidence)
    segs = rec.get("segment_context") or []
    if koi_ephem_path and kind == "plain" and segs:
        t_min = min(float(s["t_start"]) for s in segs)
        t_max = max(float(s["t_end"]) for s in segs)
        for koi in load_koi_ephemerides(koi_ephem_path, kic):
            dur = koi["duration_days"]
            tol = 0.25 * dur + 0.1
            epochs = _predicted_epochs(koi["epoch"], koi["period_days"], t_min, t_max)
            hyp_id = f"{kind}-{kic}-koi-{koi['koi_name']}"
            windows = []
            for j, ts in enumerate(epochs):
                row = {"window_id": f"{hyp_id}-w{j}", "predicted_mid_search_time": ts,
                       "predicted_mid_original_time": ts, "receipt_cadences": None,
                       "detector": _segment(rec, ts)}
                if curve is None:
                    row["state"] = "predicted window"
                else:
                    row.update(measure_window(curve[0], curve[1], ts, dur, tol))
                windows.append(row)
            hyps.append({
                "hypothesis_id": hyp_id, "source": "catalogue_koi", "koi_name": koi["koi_name"],
                "kepler_name": koi["kepler_name"], "koi_disposition": koi["koi_disposition"],
                "search_pass": None, "period_days": koi["period_days"], "epoch": koi["epoch"],
                "duration_days": dur, "sde": None, "passes_dec14": False, "n_good": 0,
                "windows_with_data": sum(w["state"] in ("measured event", "weak measurement")
                                         for w in windows) if curve is not None else len(windows),
                "queue": "catalogue",
                "disposition": "catalogue KOI ephemeris (evidence record)",
                "disposition_reason": "archived per CW-EO-001 §5.3 so weak predicted transits are retained",
                "windows": windows,
            })

    # Two-event pairs from isolated-dip search (CW-EO-001 §5.2 queue C)
    dips = isolated_dips if isolated_dips is not None else (rec.get("isolated_dips") or [])
    if dips:
        hyps.extend(_isolated_pair_hypotheses(kind, kic, rec, dips, curve, to_original_times))

    checksums = product_checksums or {}
    return {"schema": SCHEMA, "archive_version": ARCHIVE_VERSION, "kic": kic, "kind": kind,
            "time_standard": TIME_STANDARD, "source_receipt": str(receipt_path),
            "receipt_sha256": hashlib.sha256(raw).hexdigest(),
            "detrending_window_days": window_days if window_days is not None else rec.get("wotan_window_days", 3.0),
            "transform": rec.get("transform"), "injection": rec.get("injection"),
            "products": [{"key": s.get("key"), "quarter": s.get("quarter"),
                          "product_sha256": checksums.get(s.get("key"))}
                         for s in segs],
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
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("kind")
    b.add_argument("kic", type=int)
    b.add_argument("--run", default="docs/reports/CAL-V/run")
    b.add_argument("--measure", action="store_true")
    b.add_argument("--koi-ephem", default="controls/ephemeris/koi-ephem.json")
    b.add_argument("--hash-products", action="store_true")
    b.add_argument("--out", default="docs/reports/HOSTS-07/archive")
    a = ap.parse_args(argv)
    rp = Path(a.run) / a.kind / f"{a.kic}.json"
    rec_raw = json.loads(rp.read_text())
    curve = searched_curve(a.kind, rec_raw) if a.measure else None
    checksums = None
    if a.hash_products:
        keys = [s.get("key") for s in rec_raw.get("segment_context") or [] if s.get("key")]
        checksums = hash_streamed_products(keys)
    doc = build(rp, curve=curve, koi_ephem_path=a.koi_ephem, product_checksums=checksums)
    Path(a.out).mkdir(parents=True, exist_ok=True)
    out_path = Path(a.out) / f"{a.kind}-{a.kic}.json"
    out_path.write_text(dumps(doc))
    print(json.dumps({"written": str(out_path), "schema": doc["schema"],
                      "hypotheses": len(doc["hypotheses"]),
                      "products_hashed": sum(p["product_sha256"] is not None for p in doc["products"])}, indent=1))


if __name__ == "__main__":
    main()
