"""GATE-12 W1 (Claude Science, 2026-12-12): can the eclipsing-binary stages remove the noise that survives rule 1?

The secondary-eclipse, V-shape and implied-size stages (VET-14, VET-15) target eclipsing binaries. Science's check W1:
run them untuned, at loose settings, on the tune-half null curves that still leave a main- or low-list peak after
frozen rule 1 (DEC-20). If they remove <= 4 of 12, vetting v1 as built can't reach the planet-host bar, and the
noise checks (spacecraft-event timing, single-event dominance, depth chi2, rotation aliases) must be built before
any fresh-null run.

Null curves are rebuilt exactly as the search saw them: src.sde_calibration.measure is run with its TLS call
replaced by a capture, so products, binning, Wotan flattening and the reflection or year-scramble are identical.
Loose settings = the loosest values of the VET-06 grid: sec_snr >= 10, dchi2_v <= -25, plus the physical size veto.
Tune half only (held-out stars stay unseen).
"""
import json
import sys
from pathlib import Path

LOOSE_SEC, LOOSE_V = 10.0, 25.0


class _Captured(Exception):
    def __init__(self, t, f):
        self.t, self.f = t, f


def transformed_curve(kic, kind):
    """(t, f) of the transformed null curve the search ran on."""
    import src.control_bench as cb
    from src.sde_calibration import measure
    original = cb.periodic_search

    def capture(t, f, **_):
        raise _Captured(t, f)
    cb.periodic_search = capture
    try:
        measure(int(kic), full=True, transform="reflect" if kind == "reflect" else "scramble_years")
    except _Captured as c:
        return c.t, c.f
    finally:
        cb.periodic_search = original
    raise RuntimeError("search was not reached")


def loose_flags(m, size_veto):
    out = []
    if m.get("sec_snr") is not None and m["sec_snr"] >= LOOSE_SEC:
        out.append("sec")
    if m.get("dchi2_v") is not None and m["dchi2_v"] <= -LOOSE_V:
        out.append("vshape")
    if size_veto:
        out.append("size")
    return out


def run(run_dir, koi_csv, rule_path, out):
    from src.vetting_eb import mask_prior, measure
    from src.vetting_rule import decide
    from src.vetting_size import for_peak as size_for_peak, load_stellar
    from src.vetting_tune import collect
    th = json.loads(Path(rule_path).read_text())["thresholds"]
    rows = [r for r in collect(run_dir, koi_csv) if r["label"] == "null" and r["side"] == "tune"]
    surv = [r for r in rows if decide(r, th) in ("main", "low")]
    stellar = load_stellar()
    res = []
    for kind, kic in sorted({(r["kind"], r["kic"]) for r in surv}):
        rec = json.loads(Path(run_dir, kind, f"{kic}.json").read_text())
        try:
            t, f = transformed_curve(kic, kind)
        except Exception as e:
            res.append({"kind": kind, "kic": kic, "error": f"{type(e).__name__}: {e}"})
            continue
        for r in [x for x in surv if (x["kind"], x["kic"]) == (kind, kic)]:
            peak, = [p for p in rec["periodic"]["peaks"] if p["iteration"] == r["pass_number"] - 1]
            tm, fm = mask_prior(t, f, rec, peak["iteration"])
            m = measure(tm, fm, peak["period_days"], peak["epoch"], peak["duration_days"])
            sz = size_for_peak(kic, peak, stellar)
            row = {"kind": kind, "kic": kic, "pass_number": r["pass_number"], "period_days": r["period_days"],
                   "sde": r["sde"], "list": decide(r, th), "sec_snr": m.get("sec_snr"), "dchi2_v": m.get("dchi2_v"),
                   "g_best": m.get("g_best"), "rp_rjup_lo": sz.get("rp_rjup_lo"), "size_veto": sz.get("size_veto")}
            row["flags"] = loose_flags(row, sz.get("size_veto"))
            res.append(row)
            print(json.dumps(row), flush=True)
    stars = {(r["kind"], r["kic"]) for r in surv}
    removed = {(r["kind"], r["kic"]) for r in res if r.get("flags")
               and all(x.get("flags") for x in res if (x["kind"], x["kic"]) == (r["kind"], r["kic"]))}
    doc = {"check": "GATE-12 W1", "rule": rule_path, "side": "tune",
           "loose": {"sec_snr_min": LOOSE_SEC, "dchi2_v_max": -LOOSE_V, "size": True},
           "surviving_null_stars": len(stars), "stars_removed": len(removed),
           "decision_rule": "removed <= 4 of 12: build the noise checks before any fresh-null run",
           "rows": res}
    Path(out).write_text(json.dumps(doc, indent=1) + "\n")
    return doc


if __name__ == "__main__":
    d = run(*sys.argv[1:5])
    print(d["surviving_null_stars"], d["stars_removed"])
