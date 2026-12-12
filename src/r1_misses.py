"""CAL-26: why each confirmed KOI (30-730 d) on a CAL-V plain host was or wasn't recovered at search stage.

For every confirmed KOI on a searched host, rebuild the curve the search saw (src.vetting_eb.searched_curve), mask
every OTHER catalogued KOI on that host (all dispositions, any period, 2x duration, from the frozen novelty
catalogue), then measure the planet's duration-scale SNR at the catalogue ephemeris with src.calv_mes.duration_noise
(the MES R2 is judged on, DEC-18). Each planet gets one cause, checked in this order:

  recovered          a DEC-14-passing peak within 1% of the KOI period (as src.calv_score counts R1)
  few_transits       fewer than 3 transits with data in the searched curve (explained: DEC-14 needs 3)
  below_design_mes   MES < 10 (explained: below the design sensitivity, DEC-18)
  found_failed_rule  a peak within 1% of the period exists but fails DEC-14 (a rule question)
  inner_harmonics    passing peaks sit on integer multiples (2-12) of a KOI inside 30 d on the host, so unmasked
                     inner planets used up the search passes (a search-masking issue)
  alias_found        a peak at 1/3, 1/2, 2 or 3 x the period only
  search_lost        none of the above: the search stopped on other peaks (a search issue)

  python -m src.r1_misses measure RUN KOI_CSV CATALOG OUT_JSON [--workers 2]   (resumable)
  python -m src.r1_misses report OUT_JSON OUT_MD
"""
import argparse
import csv
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

DESIGN_MES = 10.0
SUSPECT_RATIO = 0.4   # our MES below this fraction of the catalogue SNR: not simply faint (TTVs, ephemeris drift)
EXPLAINED = ("few_transits", "below_design_mes")


def _near(p, q, tol=0.01):
    return abs(p / q - 1) <= tol


def classify(planet, peaks, inner_periods, passes):
    P = planet["period"]
    good = [pk for pk in peaks if passes(pk)]
    if any(_near(pk["period_days"], P) for pk in good):
        return "recovered"
    if planet.get("transits") is not None and planet["transits"] < 3:
        return "few_transits"
    if planet.get("mes") is not None and planet["mes"] < DESIGN_MES:
        return "below_design_mes"
    if any(_near(pk["period_days"], P) for pk in peaks):
        return "found_failed_rule"
    if good and inner_periods and any(any(_near(pk["period_days"], k * q) for q in inner_periods for k in range(2, 13))
                                      for pk in good):
        return "inner_harmonics"
    if any(any(_near(pk["period_days"], f * P) for f in (1 / 3, 0.5, 2, 3)) for pk in peaks):
        return "alias_found"
    return "search_lost"


def _host_job(args):
    kic, planets, others = args
    from src.calv_mes import duration_noise
    from src.vetting_eb import searched_curve
    try:
        t, f = searched_curve(kic)
    except Exception as e:
        return [{**p, "error": f"{type(e).__name__}: {e}"} for p in planets]
    out = []
    for p in planets:
        keep = np.ones(len(t), bool)
        for o in others:
            if o["name"].split()[0] == p["koi"] or not o["period"] or not o["duration_days"]:
                continue
            dt = ((t - o["t0"] + 0.5 * o["period"]) % o["period"]) - 0.5 * o["period"]
            keep &= np.abs(dt) > o["duration_days"]
        truth = {"period_days": p["period"], "epoch": p["t0"], "duration_hours": p["duration_hours"]}
        try:
            m = duration_noise(t[keep], f[keep], truth)
            out.append({**p, "mes": m["mes"], "transits": m["transits"], "beta": m["beta"],
                        "masked_fraction": float(1 - keep.mean())})
        except Exception as e:
            out.append({**p, "error": f"{type(e).__name__}: {e}"})
    return out


def run_measure(run, koi_csv, catalog, out, workers=2):
    from concurrent.futures import ProcessPoolExecutor
    hosts = {int(p.stem) for p in Path(run, "plain").glob("*.json")}
    planets = defaultdict(list)
    for r in csv.DictReader(open(koi_csv)):
        if r["koi_disposition"] == "CONFIRMED" and int(r["kepid"]) in hosts:
            planets[int(r["kepid"])].append({"kic": int(r["kepid"]), "koi": r["kepoi_name"],
                                             "period": float(r["koi_period"]), "t0": float(r["koi_time0bk"]),
                                             "duration_hours": float(r["koi_duration"]),
                                             "koi_model_snr": float(r["koi_model_snr"] or "nan")})
    others = defaultdict(list)
    for r in json.loads(Path(catalog).read_text())["rows"]:
        if r["source"] == "koi" and r["kepid"] in planets:
            others[r["kepid"]].append({"name": r["name"], "period": r["period"], "t0": r["t0"],
                                       "duration_days": r["duration_days"]})
    done = json.loads(Path(out).read_text())["rows"] if Path(out).exists() else []
    done = [d for d in done if "error" not in d]
    have = {d["koi"] for d in done}
    jobs = [(k, [p for p in ps if p["koi"] not in have], others[k]) for k, ps in planets.items()
            if any(p["koi"] not in have for p in ps)]
    print(f"{sum(len(v) for v in planets.values())} planets on {len(planets)} hosts; {len(jobs)} hosts to rebuild",
          flush=True)

    def save():
        Path(out).write_text(json.dumps({"check": "CAL-26", "run": str(run), "rows": done}, indent=1) + "\n")
    with ProcessPoolExecutor(workers) as ex:
        for res in ex.map(_host_job, jobs):
            done.extend(res)
            save()
            for r in res:
                print(r["koi"], r.get("error") or (round(r["mes"], 1), r["transits"]), flush=True)
    save()


def summarise(rows, run):
    from src.transit_consistency import passes
    out = []
    for r in rows:
        rec = json.loads(Path(run, "plain", f"{r['kic']}.json").read_text())
        out.append({**r, "cause": classify(r, rec["periodic"]["peaks"], r.get("inner_periods", []), passes),
                    "search_peaks": [(round(p["period_days"], 2), round(p["sde"], 1), bool(passes(p)))
                                     for p in rec["periodic"]["peaks"]]})
    return out


def report(measured, md_out):
    doc = json.loads(Path(measured).read_text())
    rows = [r for r in doc["rows"] if "error" not in r]
    errs = [r for r in doc["rows"] if "error" in r]
    res = summarise(rows, doc["run"])
    c = Counter(r["cause"] for r in res)
    n = len(res)
    rec = c["recovered"]
    design = [r for r in res if r["cause"] not in EXPLAINED]
    rec_d = sum(r["cause"] == "recovered" for r in design)
    from src.calv_score import wilson
    w, wd = wilson(rec, n), wilson(rec_d, len(design))
    L = ["# CAL-26: why known planets were missed (R1, search stage)", "",
         f"Generated by `python -m src.r1_misses report` from `{measured}` and the sealed CAL-V receipts.", "",
         f"- All confirmed KOIs (30-730 d) on searched hosts: recovered {rec}/{n} "
         f"({100 * rec / n:.1f}%, 95% {100 * w[0]:.0f}-{100 * w[1]:.0f}%).",
         f"- Excluding planets the search cannot be expected to find (fewer than 3 transits with data, or MES < "
         f"{DESIGN_MES:g}): recovered {rec_d}/{len(design)} ({100 * rec_d / len(design):.1f}%, 95% "
         f"{100 * wd[0]:.0f}-{100 * wd[1]:.0f}%). R1 needs >= 85% with lower bound >= 75%.",
         f"- Planets whose curve could not be rebuilt: {len(errs)}."]
    sus = [r for r in res if r["cause"] == "below_design_mes" and r["koi_model_snr"] > 0
           and r["mes"] / r["koi_model_snr"] < SUSPECT_RATIO]
    L += [f"- **Not yet explained:** {len(sus)} of the below-design misses measure MES under {SUSPECT_RATIO:g}x their "
          f"catalogue SNR (all planets: median ratio about 0.75), so they are not simply faint (TTVs, catalogue-ephemeris "
          f"drift or masking overlap): {', '.join(r['koi'] for r in sorted(sus, key=lambda r: r['koi']))}. Counting them "
          f"as unexplained misses: {rec}/{len(design) + len(sus)} ({100 * rec / (len(design) + len(sus)):.1f}%).",
          "", "| cause | planets |", "|---|---|"]
    L += [f"| {k} | {v} |" for k, v in c.most_common()]
    L += ["", "## Every miss", "", "| KOI | KIC | period (d) | catalogue SNR | our MES | transits | cause | search peaks "
          "(period/SDE, * = passes DEC-14) |", "|---|---|---|---|---|---|---|---|"]
    for r in sorted((r for r in res if r["cause"] != "recovered"), key=lambda r: (r["cause"], r["koi"])):
        pk = " ".join(f"{p}/{s}{'*' if ok else ''}" for p, s, ok in r["search_peaks"])
        L += [f"| {r['koi']} | {r['kic']} | {r['period']:.1f} | {r['koi_model_snr']:.1f} | {r['mes']:.1f} | "
              f"{r['transits']} | {r['cause']} | {pk} |"]
    Path(md_out).write_text("\n".join(L) + "\n")
    return c, (rec, n), (rec_d, len(design))


def add_inner(measured, catalog):
    """Attach each host's catalogued KOI periods inside 30 d (for the inner_harmonics cause)."""
    doc = json.loads(Path(measured).read_text())
    inner = defaultdict(list)
    for r in json.loads(Path(catalog).read_text())["rows"]:
        if r["source"] == "koi" and r["period"] and r["period"] < 30:
            inner[r["kepid"]].append(r["period"])
    for r in doc["rows"]:
        r["inner_periods"] = sorted(inner.get(r["kic"], []))
    Path(measured).write_text(json.dumps(doc, indent=1) + "\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("measure")
    for a in ("run", "koi_csv", "catalog", "out"):
        m.add_argument(a)
    m.add_argument("--workers", type=int, default=2)
    r_ = sub.add_parser("report")
    r_.add_argument("measured")
    r_.add_argument("catalog")
    r_.add_argument("md")
    a = ap.parse_args()
    if a.cmd == "measure":
        run_measure(a.run, a.koi_csv, a.catalog, a.out, a.workers)
    else:
        add_inner(a.measured, a.catalog)
        c, all_, des = report(a.measured, a.md)
        print(dict(c), all_, des)
