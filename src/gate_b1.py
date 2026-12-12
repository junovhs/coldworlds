"""CAL-35 / DEC-27 Gate B1: planted-planet recovery under routed detrending (RT) against v1, tune half.

Every CAL-V inject job was searched at 3.0 d (CAL-V) and, replanting the same frozen planet, at 1.5 d (CALV-W15).
A planted planet is recovered when an accepted DEC-14-passing peak lies within 1% of its period (src.calv_score's
count). v1 accepts the 3.0 d peaks; RT accepts 1.5 d peaks below 300 d and 3.0 d peaks at or above
(src.routed_window.routed); W15 (plain 1.5 d) is reported for reference. Jobs skipped in either search, or whose
1.5 d receipt replants a different planet, are excluded and counted.

B1 (fixed in DEC-27): RT - v1 >= +20 net on the tune half, and in the 300-730 d planted band RT - v1 >= -2.

  python -m src.gate_b1 CALV_RUN W15_INJECT_DIR OUT_JSON [--md OUT_MD]
"""
import argparse
import json
import math
from pathlib import Path

from src.routed_window import CUT_DAYS, MATCH, passing_periods, routed

BANDS = ((30.0, 100.0), (100.0, 300.0), (300.0, 730.0001))
NET_MIN, LONG_MIN = 20, -2
SAME = ("period_days", "epoch", "rp_over_rs", "a_over_rs", "inc_deg")


def band_of(p):
    for lo, hi in BANDS:
        if lo <= p < hi:
            return f"{lo:g}-{min(hi, 730):g}"
    return "out"


def hit(periods, period):
    return any(abs(p / period - 1) <= MATCH for p in periods)


def score_job(r30, r15):
    """(planted period, {config: recovered}) or (None, reason)."""
    if r30 is None or r15 is None:
        return None, "missing"
    if r30.get("status") != "ok" or r15.get("status") != "ok":
        return None, "skipped"
    a, b = r30["injection"], r15["injection"]
    if any(not math.isclose(a[k], b[k], rel_tol=1e-9, abs_tol=1e-12) for k in SAME):
        return None, "different planet"
    per = a["period_days"]
    lo, sh = passing_periods(r30), passing_periods(r15)
    return per, {"v1": hit(lo, per), "W15": hit(sh, per), "RT": hit(routed(sh, lo, CUT_DAYS), per)}


def score(calv_run, w15_inject, side_name="tune"):
    from src.vetting_tune import side
    counts = {c: {} for c in ("v1", "W15", "RT")}
    excluded, n = {}, {}
    for p in sorted(Path(calv_run, "inject").glob("*.json")):
        kic = int(p.stem)
        if side(kic) != side_name:
            continue
        q = Path(w15_inject) / p.name
        per, res = score_job(json.loads(p.read_text()), json.loads(q.read_text()) if q.exists() else None)
        if per is None:
            excluded[res] = excluded.get(res, 0) + 1
            continue
        b = band_of(per)
        n[b] = n.get(b, 0) + 1
        for c, ok in res.items():
            counts[c][b] = counts[c].get(b, 0) + ok
    tot = {c: sum(v.values()) for c, v in counts.items()}
    long_b = band_of(400.0)
    net = tot["RT"] - tot["v1"]
    long_d = counts["RT"].get(long_b, 0) - counts["v1"].get(long_b, 0)
    return {"check": "DEC-27 Gate B1", "side": side_name, "planted": n, "planted_total": sum(n.values()),
            "excluded": excluded, "recovered": counts, "recovered_total": tot, "net_rt_minus_v1": net,
            "long_band_rt_minus_v1": long_d, "bars": {"net_min": NET_MIN, "long_min": LONG_MIN},
            "b1_pass": net >= NET_MIN and long_d >= LONG_MIN}


def render(s):
    bands = [band_of(lo) for lo, _ in BANDS]
    L = ["# DEC-27 Gate B1: planted planets recovered under routed detrending (tune half, search stage)", "",
         "Produced by `python -m src.gate_b1`: each CAL-V inject job at 3.0 d against the same frozen planet replanted "
         "and searched at 1.5 d (CALV-W15). Recovered = a DEC-14-passing accepted peak within 1% of the planted period.",
         "", "| Configuration | " + " | ".join(f"{b} d" for b in bands) + " | Total |",
         "|---|" + "---|" * (len(bands) + 1)]
    L.append("| Planted | " + " | ".join(str(s["planted"].get(b, 0)) for b in bands) + f" | {s['planted_total']} |")
    for c in ("v1", "W15", "RT"):
        L.append(f"| {c} | " + " | ".join(str(s["recovered"][c].get(b, 0)) for b in bands)
                 + f" | {s['recovered_total'][c]} |")
    L += ["", f"Excluded: {s['excluded'] or 'none'}.", "",
          f"**B1: RT - v1 = {s['net_rt_minus_v1']:+d} (bar >= +{NET_MIN}); 300-730 d {s['long_band_rt_minus_v1']:+d} "
          f"(bar >= {LONG_MIN}): {'PASS' if s['b1_pass'] else 'FAIL'}.**"]
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("calv_run")
    ap.add_argument("w15_inject")
    ap.add_argument("out")
    ap.add_argument("--md")
    a = ap.parse_args(argv)
    s = score(a.calv_run, a.w15_inject)
    Path(a.out).write_text(json.dumps(s, indent=1) + "\n")
    if a.md:
        Path(a.md).write_text(render(s))
    print(render(s))


if __name__ == "__main__":
    main()
