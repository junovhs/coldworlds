"""VET-25: pixel diagnostic on null survivors at their real detector cadences (DEC-25 option c).

The pixel stages (difference-image offset, VET-18) can only veto a null false alarm if the null's "event" has
pixel evidence. Nulls are built from real stars, so it does, once the event is put back where the detector saw it:

  - year-block scrambled nulls search shifted time; each event centre is mapped back to the original target
    pixel file's time by undoing its year block's shift (src.vetting_v1.to_original_times, same rule). An event
    whose centre lies outside every shifted segment, or within one transit duration of a segment's edge, has no
    clean mapping (its window straddles two products): it is listed and left out of the measurement.
  - reflected nulls keep their time but flip the flux, so their dips are brightenings in the pixels: the
    difference image is taken as in-transit minus baseline (vetting_dio.measure(sign=-1)).

One peak per star (the best list, noise before mirrored, then the lowest pass), measured with VET-18's
dio stage unchanged. A star is "rejected" when dio_sigma >= DIO_SIGMA (VET-18's tune-side 3 sigma; 4.3% loss on
confirmed planets, over the 1% per-stage budget, so this threshold is provisional until a pixel-level injection
set exists). dio needs >= 3 quarters with a fit; a survivor with fewer is "unmeasurable", which is itself the
answer for most 3-4 transit signals.

Decision rule (issue VET-25, fixed before any result): rejects >= 4 of 8 main-list survivors (>= 50%): build
pixel nulls and count the stage against noise; rejects 0-1 of 8 (<= 12.5%): drop option (c); in between:
report and leave the choice to the next step.

  python -m src.vetting_pixel_null RUN NULL_ACCOUNTING_JSON OUT_JSON [--md OUT_MD] [--workers 8]
"""
import argparse
import hashlib
import json
import warnings
from pathlib import Path

DIO_SIGMA = 3.0
RANK = {"main": 2, "low": 1}


def pick_peaks(peaks):
    """One peak per (kind, kic): best list, noise before mirrored, lowest pass."""
    best = {}
    for p in peaks:
        k = (p["kind"], p["kic"])
        key = (RANK.get(p["list"], 0), p["class"] == "noise", -p["pass_number"])
        if k not in best or key > best[k][0]:
            best[k] = (key, p)
    return [v[1] for _, v in sorted(best.items())]


def map_epochs(receipt, epochs, duration):
    """(mapped, unmapped): scrambled event centres back to original time; reflected/unscrambled unchanged."""
    perm = receipt.get("year_block_old_to_new")
    if not perm:
        return [float(e) for e in epochs], []
    perm = {int(k): int(v) for k, v in perm.items()}
    year = receipt["year_length_days"]
    segs = []
    for s in receipt.get("segment_context") or []:
        if s.get("quarter") is None:
            continue
        old = int(s["quarter"]) // 4
        shift = (perm.get(old, old) - old) * year
        segs.append((s["t_start"] + shift, s["t_end"] + shift, shift))
    mapped, unmapped = [], []
    for t in epochs:
        hits = [(a, b, sh) for a, b, sh in segs if a <= t <= b]
        if len(hits) == 1 and hits[0][0] + duration <= t <= hits[0][1] - duration:
            mapped.append(float(t - hits[0][2]))
        else:
            unmapped.append(float(t))
    return mapped, unmapped


def _one(args):
    run, p = args
    from src.vetting_centroid_offset import peak_epochs
    from src.vetting_dio import measure
    raw = Path(run, p["kind"], f"{p['kic']}.json").read_bytes()
    rec = json.loads(raw)
    peak, = [q for q in rec["periodic"]["peaks"] if q["iteration"] == p["pass_number"] - 1]
    dur = float(peak["duration_days"])
    mapped, unmapped = map_epochs(rec, peak_epochs(peak), dur)
    row = {k: p[k] for k in ("kind", "kic", "pass_number", "period_days", "n_good", "list", "class")}
    row.update(receipt_sha256=hashlib.sha256(raw).hexdigest(), events_mapped=len(mapped),
               events_unmapped=unmapped, sign=-1 if p["kind"] == "reflect" else 1)
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            # null receipts carry the product keys in segment_context (segments is a count)
            src_rec = rec if isinstance(rec.get("segments"), list) else {**rec, "segments": rec["segment_context"]}
            res = measure(src_rec, peak, seed=int(p["kic"]) * 10 + int(p["pass_number"]), epochs=mapped,
                          sign=row["sign"])
        row.update({k: v for k, v in res.items() if k != "pixel_frame"})
    except Exception as e:   # recorded, never dropped
        row["error"] = f"{type(e).__name__}: {e}"
    return row


def verdict(row):
    if "error" in row:
        return "error"
    if row.get("dio_sigma") is None:
        return "unmeasurable"
    return "rejected" if row["dio_sigma"] >= DIO_SIGMA else "kept"


def decide(rows, group):
    """Apply the issue's rule as fractions of the targeted group (8 main-list stars when written)."""
    rs = [r for r in rows if group(r)]
    n, k = len(rs), sum(verdict(r) == "rejected" for r in rs)
    if not n:
        return {"stars": 0, "rejected": 0, "decision": "no stars"}
    if any(verdict(r) == "error" for r in rs):
        return {"stars": n, "rejected": k, "decision": "incomplete: errors"}
    frac = k / n
    d = ("build pixel nulls" if frac >= 0.5 else "drop option (c)" if frac <= 1 / 8 else "in between: report")
    return {"stars": n, "rejected": k, "fraction": frac, "decision": d}


def summarize(rows):
    return {"main_list_noise": decide(rows, lambda r: r["class"] == "noise" and r["list"] == "main"),
            "all_noise": decide(rows, lambda r: r["class"] == "noise"),
            "all_survivors": decide(rows, lambda r: True),
            "verdicts": {v: sum(verdict(r) == v for r in rows)
                         for v in ("rejected", "kept", "unmeasurable", "error")}}


def render_md(s):
    L = ["# VET-25: difference-image offset on tune-half null survivors at their real cadences", "",
         f"Generated by `python -m src.vetting_pixel_null` from `{s['accounting']}` (VET-23 survivors, DEC-25 tiers) "
         f"and sealed CAL-V receipts. Scrambled events mapped back to original time; reflected events measured as "
         f"brightenings. Rejected = dio_sigma >= {DIO_SIGMA:g} (provisional: VET-18's threshold, 4.3% loss on "
         "confirmed planets; no pixel-level injection set yet). dio needs >= 3 quarters with a fit.", "",
         "| Group | Stars | Rejected | Decision (>= 50%: build pixel nulls; <= 1/8: drop) |", "|---|---|---|---|"]
    for g in ("main_list_noise", "all_noise", "all_survivors"):
        d = s["summary"][g]
        L.append(f"| {g.replace('_', ' ')} | {d['stars']} | {d['rejected']} | {d['decision']} |")
    v = s["summary"]["verdicts"]
    L += ["", f"Verdicts: {v['rejected']} rejected, {v['kept']} kept, {v['unmeasurable']} unmeasurable "
          f"(fewer than 3 quarters with a fit), {v['error']} errors.", "",
          "| Kind | KIC | Pass | Period (d) | N_good | List | Class | Events mapped | Unmapped | Quarters fitted | dio_sigma | Offset (\") | Verdict |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in s["rows"]:
        sig = "n/a" if r.get("dio_sigma") is None else f"{r['dio_sigma']:.1f}"
        off = "n/a" if r.get("dio_offset_arcsec") is None else f"{r['dio_offset_arcsec']:.2f}"
        L.append(f"| {r['kind']} | {r['kic']} | {r['pass_number']} | {r['period_days']:.1f} | {r['n_good']} | "
                 f"{r['list']} | {r['class']} | {r['events_mapped']} | {len(r['events_unmapped'])} | "
                 f"{r.get('dio_quarters', 'n/a')} | {sig} | {off} | {verdict(r)}"
                 + (f" ({r['error']})" if "error" in r else "") + " |")
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("accounting")
    ap.add_argument("out")
    ap.add_argument("--md")
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args(argv)
    from concurrent.futures import ProcessPoolExecutor
    picks = pick_peaks(json.loads(Path(a.accounting).read_text())["peaks"])
    with ProcessPoolExecutor(a.workers) as ex:
        rows = list(ex.map(_one, [(a.run, p) for p in picks]))
    for r in rows:
        print(r["kind"], r["kic"], verdict(r), r.get("dio_sigma"), r.get("error"), flush=True)
    s = {"check": "VET-25", "accounting": a.accounting, "run": a.run, "dio_sigma_threshold": DIO_SIGMA,
         "summary": summarize(rows), "rows": rows}
    Path(a.out).write_text(json.dumps(s, indent=1) + "\n")
    if a.md:
        Path(a.md).write_text(render_md(s))
    print(json.dumps(s["summary"], indent=1))


if __name__ == "__main__":
    main()
