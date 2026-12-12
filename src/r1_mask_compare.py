"""CAL-30: score R1-MASK (known-planet mask on) against CAL-V's unmasked receipts, planet by planet.

For each confirmed 30-730 d KOI on the 246 CAL-V known-planet hosts (the R1 denominator, 290 planets), a planet
counts as recovered exactly as src.calv_score counts R1: a DEC-14-passing peak within 1% of the KOI period. Each
planet is then labelled kept (found both ways), gained (found only with the mask), lost (found only without it)
or missed (neither).

For every lost or missed planet, `clipped` is the fraction of the planet's own in-transit time (catalogue
ephemeris, 1x catalogue duration) that falls inside the mask windows of the host's other KOIs, measured on a
29.4 min grid over the receipt's coverage segments (no light curve download needed). A large clipped fraction
means the mask hid the planet (the Kepler-87 c failure, DEC-26).

  python -m src.r1_mask_compare RUN CALV_RUN KOI_CSV CATALOG OUT_JSON OUT_MD [TITLE]
"""
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

from src.calv_score import wilson
from src.known_mask import keep_mask, load_entries
from src.transit_consistency import passes
from src.vetting_tune import koi_periods

CADENCE_D = 0.0204336
R1_BAR = 0.85


def _grid(coverage):
    return np.concatenate([np.arange(a, b, CADENCE_D) for a, b in coverage]) if coverage else np.zeros(0)


def clipped_fraction(t, period, t0, duration, others):
    """Share of the planet's in-transit grid points removed by the other KOIs' mask windows."""
    phase = (t - t0 + period / 2) % period - period / 2
    intr = np.abs(phase) <= duration / 2
    if not intr.any():
        return None
    keep = keep_mask(t[intr], others)
    return float(1 - keep.mean())


def found(receipt, period):
    if receipt is None or receipt.get("status") != "ok":
        return None
    return any(abs(pk["period_days"] / period - 1) <= 0.01 for pk in receipt["periodic"]["peaks"] if passes(pk))


def _load(run, kic):
    p = Path(run) / "plain" / f"{kic}.json"
    return json.loads(p.read_text()) if p.exists() else None


def compare(masked_run, unmasked_run, koi_csv, catalog):
    kois = koi_periods(koi_csv)
    cat = {r["name"].split(" ")[0]: r for r in json.loads(Path(catalog).read_text())["rows"] if r["source"] == "koi"}
    rows = []
    for p in sorted((Path(masked_run) / "plain").glob("*.json")):
        kic = int(p.stem)
        m, u = json.loads(p.read_text()), _load(unmasked_run, kic)
        km = m.get("known_mask") or {}
        for lab, period, name in kois.get(kic, []):
            if lab != "known":
                continue
            fm, fu = found(m, period), found(u, period)
            state = {(True, True): "kept", (True, False): "gained", (False, True): "lost",
                     (False, False): "missed"}.get((bool(fm), bool(fu)))
            row = {"kic": kic, "koi": name, "period": period, "masked_found": fm, "unmasked_found": fu,
                   "state": state, "masked_fraction": km.get("masked_fraction"), "n_masked_kois": len(km.get("masked", []))}
            if state in ("lost", "missed") and km:
                me = cat.get(name.split(" ")[0])
                others = load_entries(catalog, kic, keep_names=km.get("kept_in_curve", []))["entries"]
                if me and me.get("duration_days") and me.get("t0") is not None:
                    row["clipped"] = clipped_fraction(_grid(m.get("coverage", [])), period, float(me["t0"]),
                                                      float(me["duration_days"]), others)
                    row["duration_h"] = float(me["duration_days"]) * 24
            if state in ("lost", "missed"):
                row["masked_peaks"] = [round(pk["period_days"], 3) for pk in m["periodic"]["peaks"] if passes(pk)]
            rows.append(row)
    n = len(rows)
    rec_m = sum(bool(r["masked_found"]) for r in rows)
    rec_u = sum(bool(r["unmasked_found"]) for r in rows)
    states = Counter(r["state"] for r in rows)
    long_ = [r for r in rows if r["period"] >= 100]
    return {
        "schema": "coldworlds.r1-mask-compare.v1", "vetting_applied": False,
        "planets": n, "hosts": len({r["kic"] for r in rows}),
        "masked": {"recovered": rec_m, "fraction": rec_m / n if n else None, "wilson95": wilson(rec_m, n),
                   "long_ge_100d": [sum(bool(r["masked_found"]) for r in long_), len(long_)]},
        "unmasked": {"recovered": rec_u, "fraction": rec_u / n if n else None, "wilson95": wilson(rec_u, n),
                     "long_ge_100d": [sum(bool(r["unmasked_found"]) for r in long_), len(long_)]},
        "states": dict(states),
        "r1_bar": R1_BAR, "needed_for_bar": int(np.ceil(R1_BAR * n)),
        "rows": rows,
    }


def render(s):
    m, u, st = s["masked"], s["unmasked"], s["states"]
    pct = lambda x: f"{100 * x:.1f}%"
    L = [
        f"# R1 per planet: {s.get('title', 'this run against CAL-V')}",
        "",
        "Search stage only (no vetting). A planet is recovered when a DEC-14-passing peak lies within 1% of its "
        "catalogue period, the same count CAL-V used. Produced by `python -m src.r1_mask_compare`.",
        "",
        f"| | Recovered of {s['planets']} | Share | Wilson 95% | P >= 100 d |",
        "|---|---|---|---|---|",
        f"| CAL-V (v1) | {u['recovered']} | {pct(u['fraction'])} | {pct(u['wilson95'][0])}-{pct(u['wilson95'][1])} "
        f"| {u['long_ge_100d'][0]}/{u['long_ge_100d'][1]} |",
        f"| This run | {m['recovered']} | {pct(m['fraction'])} | {pct(m['wilson95'][0])}-{pct(m['wilson95'][1])} "
        f"| {m['long_ge_100d'][0]}/{m['long_ge_100d'][1]} |",
        "",
        f"R1's bar is {int(100 * s['r1_bar'])}%, i.e. {s['needed_for_bar']}/{s['planets']}.",
        "",
        f"Per planet: kept {st.get('kept', 0)}, gained {st.get('gained', 0)}, lost {st.get('lost', 0)}, "
        f"missed both ways {st.get('missed', 0)}.",
        "",
    ]
    for label in ("gained", "lost"):
        rs = [r for r in s["rows"] if r["state"] == label]
        if not rs:
            continue
        L += [f"## {label.capitalize()} ({len(rs)})", "", "| KIC | KOI | Period (d) | KOIs masked | Data masked | "
              "Own transit clipped | Duration (h) | Masked-run passing peaks (d) |", "|---|---|---|---|---|---|---|---|"]
        for r in rs:
            c = r.get("clipped")
            L.append(f"| {r['kic']} | {r['koi']} | {r['period']:.2f} | {r['n_masked_kois']} | "
                     f"{pct(r['masked_fraction'] or 0)} | {'' if c is None else pct(c)} | "
                     f"{r.get('duration_h', 0):.1f} | {', '.join(map(str, r.get('masked_peaks', [])))} |")
        L.append("")
    ms = [r for r in s["rows"] if r["state"] == "missed"]
    L += [f"## Missed both ways ({len(ms)})", ""]
    if any("clipped" in r for r in ms):
        clip = Counter("clipped >= 10%" if (r.get("clipped") or 0) >= 0.10 else "not clipped" for r in ms)
        L.append(f"Own transit clipped by sibling masks: {dict(clip)}.")
    L += [", ".join(r["koi"] for r in ms) + ".", "", "Their causes at 3.0 d are in `docs/reports/CAL-V/r1-misses.md` (CAL-26).", ""]
    return "\n".join(L)


if __name__ == "__main__":
    masked, unmasked, koi_csv, catalog, out_json, out_md = sys.argv[1:7]
    s = compare(masked, unmasked, koi_csv, catalog)
    if len(sys.argv) > 7:
        s["title"] = sys.argv[7]
    Path(out_json).write_text(json.dumps(s, indent=1) + "\n")
    Path(out_md).write_text(render(s) + "\n")
    print(json.dumps({k: s[k] for k in ("planets", "masked", "unmasked", "states")}, indent=1))
