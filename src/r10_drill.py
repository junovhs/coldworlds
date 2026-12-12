"""R10 drill (GATE-03): do the grind stop rules stay quiet on a clean chunk and stop on broken ones?

Provisional, at search stage: vetting v1 is not frozen yet, so `survives` is the DEC-14 rule (src.stop_rules'
default) and the baseline is built from CAL-V's tune half at search stage. The drill is re-run with the frozen
vetting rule and its baseline once VET-06 is frozen; the mechanism under test (each rule reading receipts and
stopping the grind) is the same.

  baseline   from CAL-V's tune half (src.vetting_tune.side): injection completeness at target SNR >= 10 with
             >= 3 transits, null curves with a passing peak per curve, new (R8 novelty: not "known") passing
             peaks per plain host, 20 tune-half plain hosts as control stars with their CAL-V peaks as reference,
             and the CAL-V search fingerprint
  clean      CAL-V's held-out half (search-stage receipts only; no vetting decision is made on them), with the
             20 control stars' own CAL-V receipts: every rule should stay quiet
  window     the clean chunk with the plain hosts and control stars replaced by their R1-W15 receipts (a real run
             at a 1.5 d detrending window instead of 3.0 d): S7 and S6 must fire
  injector   the clean chunk with the planted signal removed from every second injection receipt (passing peaks
             within 1% of the planted period deleted, as if the injector had silently failed): S1 must fire

Chunks are folders of symlinks to sealed receipts (and, for "injector", edited copies), built under OUT.
  python -m src.r10_drill CALV_RUN R1W15_RUN CATALOG OUT_DIR OUT_JSON OUT_MD
"""
import json
import os
import sys
from pathlib import Path

from src.novelty import load, match, peak_epochs
from src.stop_rules import check, fingerprint
from src.transit_consistency import passes
from src.vetting_tune import side

DESIGN_SNR = 10.0
N_CONTROLS = 20
REAL_NEW_PER_HOST = 1e-3    # planning figure: 2-4 new planets over 3,521 hosts (DEC-23), stated, not measured
KINDS = ("plain", "inject", "reflect", "scramble")


def _load_run(run):
    out = {}
    for kind in KINDS:
        for p in sorted((Path(run) / kind).glob("*.json")):
            r = json.loads(p.read_text())
            out[(kind, int(r["archive_id"]))] = (p, r)
    return out


def novelty_fn(catalog):
    idx = load(catalog)

    def is_new(receipt, peak):
        return match(int(receipt["archive_id"]), peak_epochs(receipt, peak), idx)["status"] != "known"
    return is_new


def build_baseline(calv, is_new):
    inj_n = inj_hit = null_n = null_pass = plain_n = plain_new = 0
    controls, prints = {}, set()
    for (kind, kic), (_, r) in sorted(calv.items()):
        if side(kic) != "tune" or r["status"] != "ok":
            continue
        prints.add(fingerprint(r))
        good = [pk for pk in r["periodic"]["peaks"] if passes(pk)]
        if kind == "inject":
            inj = r["injection"]
            if inj["transits_with_data"] >= 3 and inj["target_snr"] >= DESIGN_SNR:
                inj_n += 1
                inj_hit += any(abs(pk["period_days"] / inj["period_days"] - 1) <= 0.01 for pk in good)
        elif kind in ("reflect", "scramble"):
            null_n += 1
            null_pass += bool(good)
        else:
            plain_n += 1
            plain_new += sum(is_new(r, pk) for pk in good)
            if len(controls) < N_CONTROLS:
                controls[str(kic)] = [{"period_days": pk["period_days"], "sde": pk["sde"]} for pk in good]
    if len(prints) != 1:
        raise ValueError(f"CAL-V tune half carries {len(prints)} search fingerprints")
    return {"provisional": "search stage (DEC-14), built from CAL-V's tune half; rebuild with vetting v1 frozen",
            "design_snr": DESIGN_SNR, "completeness": inj_hit / inj_n, "inject_n": inj_n,
            "null_survival_rate": null_pass / null_n, "null_n": null_n,
            "forecast_per_star": {"real_new": REAL_NEW_PER_HOST, "false_alarms": plain_new / plain_n},
            "plain_n": plain_n, "fingerprint": prints.pop(), "controls": controls}


def _link(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists() or dst.is_symlink():
        dst.unlink()
    os.symlink(Path(src).resolve(), dst)


def build_chunk(out, calv, base, replace_plain=None, break_injector=False):
    out = Path(out)
    for kind in KINDS + ("control",):
        (out / kind).mkdir(parents=True, exist_ok=True)
        for f in (out / kind).glob("*.json"):
            f.unlink()
    n_inj = 0
    for (kind, kic), (p, r) in sorted(calv.items()):
        if side(kic) != "hold":
            continue
        dst = out / kind / f"{kic}.json"
        if kind == "plain" and replace_plain is not None:
            if (kic_r := replace_plain.get(kic)) is not None:
                _link(kic_r, dst)
            continue
        if kind == "inject" and break_injector and r["status"] == "ok":
            n_inj += 1
            if n_inj % 2 == 0:
                inj = r["injection"]
                r = {**r, "periodic": {**r["periodic"], "peaks": [
                    pk for pk in r["periodic"]["peaks"] if abs(pk["period_days"] / inj["period_days"] - 1) > 0.01]}}
                dst.write_text(json.dumps(r))
                continue
        _link(p, dst)
    for kic in base["controls"]:
        src = (replace_plain or {}).get(int(kic)) or calv[("plain", int(kic))][0]
        _link(src, out / "control" / f"{kic}.json")
    return out


def run(calv_run, r1w15_run, catalog, out_dir, out_json):
    calv = _load_run(calv_run)
    is_new = novelty_fn(catalog)
    base = build_baseline(calv, is_new)
    w15 = {int(p.stem): p for p in sorted((Path(r1w15_run) / "plain").glob("*.json"))}
    chunks = {
        "clean": build_chunk(Path(out_dir) / "clean", calv, base),
        "window": build_chunk(Path(out_dir) / "window", calv, base, replace_plain=w15),
        "injector": build_chunk(Path(out_dir) / "injector", calv, base, break_injector=True),
    }
    expect = {"clean": set(), "window": {"S6", "S7"}, "injector": {"S1"}}
    res = {}
    for name, d in chunks.items():
        out = check(d, base, is_new=is_new)
        fired = {r["rule"] for r in out["rules"] if r["fired"]}
        res[name] = {"stop": out["stop"], "fired": sorted(fired), "expected": sorted(expect[name]),
                     "as_expected": expect[name] <= fired and (bool(expect[name]) or not fired),
                     "rules": out["rules"], "summary": {k: v for k, v in out["summary"].items()
                                                        if k not in ("candidates", "controls", "fingerprints")}}
    doc = {"schema": "coldworlds.r10-drill.v1", "baseline": {k: v for k, v in base.items() if k != "fingerprint"},
           "chunks": res, "passed": all(c["as_expected"] for c in res.values())}
    Path(out_json).write_text(json.dumps(doc, indent=1, default=str) + "\n")
    return doc


def render(doc):
    b = doc["baseline"]
    L = ["# R10 drill: grind stop rules on a clean chunk and two broken ones (provisional, search stage)", "",
         f"Produced by `python -m src.r10_drill`. **Result: {'passed' if doc['passed'] else 'FAILED'}.** "
         "Vetting v1 is not frozen, so this runs at search stage (DEC-14) with a baseline from CAL-V's tune half; it "
         "is re-run once vetting v1 is frozen.", "",
         f"Baseline: completeness {b['completeness']:.3f} ({b['inject_n']} injections at target SNR >= {b['design_snr']:.0f}), "
         f"null curves with a passing peak {b['null_survival_rate']:.4f} per curve ({b['null_n']}), new passing peaks "
         f"{b['forecast_per_star']['false_alarms']:.4f} per plain host ({b['plain_n']}), {len(b['controls'])} control stars.", ""]
    for name, c in doc["chunks"].items():
        L += [f"## {name}: stop = {c['stop']}, fired {', '.join(c['fired']) or 'none'} "
              f"(expected {', '.join(c['expected']) or 'none'}) {'✓' if c['as_expected'] else '✗'}", ""]
        L += [f"- {r['rule']} {'FIRED' if r['fired'] else 'quiet'}: {r['why']}" for r in c["rules"]]
        L.append("")
    return "\n".join(L)


if __name__ == "__main__":
    calv_run, r1w15_run, catalog, out_dir, out_json, out_md = sys.argv[1:7]
    doc = run(calv_run, r1w15_run, catalog, out_dir, out_json)
    Path(out_md).write_text(render(doc) + "\n")
    print({k: (c["fired"], c["as_expected"]) for k, c in doc["chunks"].items()}, "passed" if doc["passed"] else "FAILED")
