"""VET-23: after-vetting null accounting with mirrored astrophysics removed (DEC-25, Claude Science VET-21 Q2).

A reflected null curve is the original light curve flipped about its median (src.calib_campaign invert_flux),
so a real periodic brightening on the star becomes a train of perfectly consistent dips. Those are not noise
false alarms. Rule, fixed before any new null block is examined:

  a reflected-null survivor peak is "mirrored astrophysics" if it has >= MIRROR_MIN_EVENTS events with data and
  per-event depth chi2_red <= MIRROR_MAX_CHI2R (src.vetting_noise.measure on the reflected curve, whose
  per-event consistency equals the original brightening's); it is logged and removed from the noise term.
  Otherwise it counts as noise. Scrambled nulls are never reclassified. A survivor with no measurement counts
  as noise and is reported as unmeasured, never dropped.

Counting is per star (a star counts once, on the best list any of its noise peaks reaches). Both families are
kept; the adopted noise rate pools them unless they differ beyond chance (two-sided Fisher exact p < 0.05 on
main-list stars per curve), in which case the higher family rate is used. The exact one-sided 95% upper limit
goes with the adopted rate (R4 and CAL-16 are judged on upper limits).

This is accounting, not a vetting stage: it costs no planted loss.

  python -m src.null_accounting RUN KOI_CSV RULE_JSON MEASURED_JSON OUT_JSON [--side tune] [--md OUT_MD]
MEASURED_JSON is src.vetting_noise measure output for the same side (rows keyed by kind, kic, pass_number).
"""
import argparse
import json
from pathlib import Path

from scipy.stats import beta, fisher_exact

MIRROR_MIN_EVENTS = 10
MIRROR_MAX_CHI2R = 2.0
FISHER_P = 0.05
KINDS = ("reflect", "scramble")


def is_mirrored(row, m):
    """m: the vetting_noise measurement for this peak (or None)."""
    if row["kind"] != "reflect" or not m:
        return False
    n, c = m.get("n_events"), m.get("depth_chi2r")
    return n is not None and c is not None and n >= MIRROR_MIN_EVENTS and c <= MIRROR_MAX_CHI2R


def upper95(k, n):
    """Exact one-sided 95% upper limit on a binomial rate."""
    return 1.0 if k >= n else float(beta.ppf(0.95, k + 1, n - k))


def account(rows, th, measured, null_curves):
    """rows: src.vetting_tune.collect rows for one side (with n_good). measured: {(kind, kic, pass): row}.
    null_curves: {kind: number of null curves searched on this side}. Returns the per-family table."""
    from src.vetting_rule import decide
    fam = {k: {"curves": null_curves.get(k, 0), "stars": {}} for k in KINDS}
    peaks = []
    for r in rows:
        if r["label"] != "null" or r["kind"] not in fam:
            continue
        lst = decide(r, th)
        if lst == "veto":
            continue
        m = measured.get((r["kind"], r["kic"], r["pass_number"]))
        mir = is_mirrored(r, m)
        peaks.append({"kind": r["kind"], "kic": r["kic"], "pass_number": r["pass_number"],
                      "period_days": round(r["period_days"], 3), "n_good": r["n_good"], "list": lst,
                      "measured": m is not None, "n_events": (m or {}).get("n_events"),
                      "depth_chi2r": (m or {}).get("depth_chi2r"),
                      "class": "mirrored" if mir else "noise"})
    rank = {"main": 2, "low": 1}
    for p in peaks:
        s = fam[p["kind"]]["stars"].setdefault(p["kic"], {"noise": None, "mirrored": False})
        if p["class"] == "mirrored":
            s["mirrored"] = True
        elif s["noise"] is None or rank[p["list"]] > rank[s["noise"]]:
            s["noise"] = p["list"]
    out = {"families": {}, "peaks": peaks}
    for k, f in fam.items():
        st = f["stars"].values()
        main = sum(s["noise"] == "main" for s in st)
        out["families"][k] = {
            "curves": f["curves"], "noise_main_stars": main, "noise_low_stars": sum(s["noise"] == "low" for s in st),
            "mirrored_only_stars": sum(s["mirrored"] and s["noise"] is None for s in st),
            "unmeasured_peaks": sum(not p["measured"] for p in peaks if p["kind"] == k),
            "main_rate": main / f["curves"] if f["curves"] else None,
            "main_upper95": upper95(main, f["curves"]) if f["curves"] else None,
            "main_kics": sorted(kic for kic, s in f["stars"].items() if s["noise"] == "main")}
    a, b = out["families"]["reflect"], out["families"]["scramble"]
    if a["curves"] and b["curves"]:
        p = float(fisher_exact([[a["noise_main_stars"], a["curves"] - a["noise_main_stars"]],
                                [b["noise_main_stars"], b["curves"] - b["noise_main_stars"]]])[1])
        k, n = a["noise_main_stars"] + b["noise_main_stars"], a["curves"] + b["curves"]
        if p >= FISHER_P:
            adopted = {"basis": "pooled", "main_stars": k, "curves": n}
        else:
            hi = a if a["main_rate"] >= b["main_rate"] else b
            adopted = {"basis": "higher family (Fisher p < 0.05)", "main_stars": hi["noise_main_stars"],
                       "curves": hi["curves"]}
        adopted["rate"] = adopted["main_stars"] / adopted["curves"]
        adopted["upper95"] = upper95(adopted["main_stars"], adopted["curves"])
        out["fisher_p"] = p
        out["adopted"] = adopted
    return out


def null_curves_on_side(run, side_name):
    from src.vetting_tune import side
    n = {}
    for k in KINDS:
        n[k] = 0
        for p in (Path(run) / k).glob("*.json"):
            r = json.loads(p.read_text())
            n[k] += r.get("status") == "ok" and side(int(r["archive_id"])) == side_name
    return n


def render_md(s):
    lines = ["# VET-23: null survivors with mirrored astrophysics removed (DEC-25)", "",
             f"Generated by `python -m src.null_accounting` on the {s['side']} half, rule `{s['rule']}`, with the DEC-25 "
             f"main-list tier (N_good >= 4). A reflected survivor with >= {MIRROR_MIN_EVENTS} events and depth "
             f"chi2_red <= {MIRROR_MAX_CHI2R:g} is mirrored astrophysics (a real brightening flipped into dips) and "
             "leaves the noise term. Counts are stars.", "",
             "| Null family | Curves | Noise main-list stars | Noise low-list stars | Mirrored only | Main rate | 95% upper limit |",
             "|---|---|---|---|---|---|---|"]
    for k, f in s["families"].items():
        lines.append(f"| {k} | {f['curves']} | {f['noise_main_stars']} | {f['noise_low_stars']} | "
                     f"{f['mirrored_only_stars']} | {f['main_rate']:.2e} | {f['main_upper95']:.2e} |")
    a = s.get("adopted")
    if a:
        lines += ["", f"Fisher exact p (reflected vs scrambled main-list rate) = {s['fisher_p']:.2f}, so the adopted "
                  f"rate is **{a['basis']}: {a['main_stars']}/{a['curves']} = {a['rate']:.2e}, 95% upper limit "
                  f"{a['upper95']:.2e}**."]
    lines += ["", "| Family | KIC | Pass | Period (d) | N_good | List | Events measured | Depth chi2_red | Class |",
              "|---|---|---|---|---|---|---|---|---|"]
    for p in sorted(s["peaks"], key=lambda p: (p["kind"], p["kic"], p["pass_number"])):
        c = "n/a" if p["depth_chi2r"] is None else f"{p['depth_chi2r']:.2f}"
        lines.append(f"| {p['kind']} | {p['kic']} | {p['pass_number']} | {p['period_days']:.1f} | {p['n_good']} | "
                     f"{p['list']} | {p['n_events'] if p['n_events'] is not None else 'n/a'} | {c} | {p['class']} |")
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for a in ("run", "koi_csv", "rule", "measured", "out"):
        ap.add_argument(a)
    ap.add_argument("--side", default="tune")
    ap.add_argument("--md")
    a = ap.parse_args(argv)
    from src.vetting_tune import collect
    th = json.loads(Path(a.rule).read_text())["thresholds"]
    rows = [r for r in collect(a.run, a.koi_csv) if r["side"] == a.side]
    meas = {(m["kind"], m["kic"], m["pass_number"]): m for m in json.loads(Path(a.measured).read_text())["rows"]
            if "error" not in m}
    s = {"check": "VET-23", "side": a.side, "rule": a.rule, "measured": a.measured,
         **account(rows, th, meas, null_curves_on_side(a.run, a.side))}
    Path(a.out).write_text(json.dumps(s, indent=1) + "\n")
    if a.md:
        Path(a.md).write_text(render_md(s))
    print(json.dumps({"families": {k: {x: v[x] for x in ("curves", "noise_main_stars", "main_kics")}
                                   for k, v in s["families"].items()}, "adopted": s.get("adopted")}, indent=1))


if __name__ == "__main__":
    main()
