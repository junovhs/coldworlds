"""R10 grind stop rules S1-S7 (DEC-17; Claude Science Q3, SCIENCE-ANSWERS-2026-12-11).

The grind runs in chunks of about 10,000 stars, each salted with 5% blind injections, 5% null curves and 20
fixed control stars. After every chunk, `check` compares the chunk's receipts with a frozen baseline (built
from CAL-V and the frozen vetting rule) and the chunks before it, and says which rules fire:

  S1 completeness drift   injections at or above the design SNR are recovered less often than the baseline
                          completeness (one-sided Fisher exact against the baseline's counts, p < ALPHA;
                          binomial on the rate if the baseline carries no counts)
  S2 false-alarm budget   null curves survive vetting more often than the calibrated rate (as S1)
  S3 candidate excess     new candidates on plain stars exceed 3x the forecast, and the excess is not
                          chance (Poisson, p < ALPHA), so one stray candidate on a 0.2 forecast can't trip it
  S4 yield floor          zero new candidates once the cumulative forecast of real new ones reaches 5
  S5 clustering           candidate transit events shared across stars, periods at Kepler-year aliases, or
                          one CCD channel holding far more candidate stars than its share of the data
  S6 control determinism  a control star's passing peaks differ from its reference (R6 tolerances:
                          same peaks, |dSDE| <= 0.1, |dP/P| <= 1e-4), or a control failed to run
  S7 environment change   search settings or library versions differ from the frozen fingerprint, or
                          differ between receipts within the chunk, or the chunk's env.json differs

Any rule firing stops the grind until the cause is written down (docs/runs/README.md escalation rules).
`survives(receipt, peak)` is the production vetting decision; it defaults to the DEC-14 search-stage rule
until vetting v1 is frozen. `is_new(receipt, peak)` is the R8 novelty decision; it defaults to "new".
Usage: python -m src.stop_rules <chunk_dir> <baseline.json> [<history.json>]
"""
import json
import math
import sys
from collections import Counter
from pathlib import Path

from scipy.stats import binom, fisher_exact, poisson

from src.transit_consistency import passes

ALPHA = 0.01
EXCESS_FACTOR = 3.0
YIELD_FLOOR_FORECAST = 5.0
SHARED_EPOCH_DAYS = 0.5
KEPLER_YEAR = 372.5
ALIAS_PERIODS = (KEPLER_YEAR / 2, KEPLER_YEAR, KEPLER_YEAR * 2)
ALIAS_TOL = 0.01
ALIAS_CHANCE = 0.0125     # share of a log-uniform 30-730 d prior within 1% of 186.25 or 372.5 d
MIN_CLUSTER = 3           # never fire a clustering test on fewer than this many hits
DSDE_MAX = 0.1
DPERIOD_MAX = 1e-4
NULL_KINDS = ("reflect", "scramble", "null")


def _search_peak(receipt, peak):
    return passes(peak)


def _always_new(receipt, peak):
    return True


def events(peak):
    return [w["epoch"] for w in peak.get("windows", []) if w.get("cadences", 0) > 0]


def channel_at(receipt, t):
    for s in receipt.get("segment_context", []):
        if s["t_start"] <= t <= s["t_end"]:
            return s.get("channel")
    return None


def fingerprint(receipt):
    p = receipt.get("periodic", {})
    return json.dumps({"settings": p.get("settings"), "versions": p.get("versions")}, sort_keys=True)


def _receipts(chunk_dir, kinds):
    for kind in kinds:
        for path in sorted((Path(chunk_dir) / kind).glob("*.json")):
            yield kind, json.loads(path.read_text())


def summarize(chunk_dir, design_snr, survives=_search_peak, is_new=_always_new):
    """Reduce one chunk's receipts to the counts the stop rules read."""
    s = {"inject_n": 0, "inject_hit": 0, "null_n": 0, "null_survive": 0, "plain_n": 0, "failed": 0,
         "candidates": [], "channel_share": Counter(), "fingerprints": Counter(), "controls": {}}
    kinds = ("plain", "inject", "control") + NULL_KINDS
    for kind, r in _receipts(chunk_dir, kinds):
        if kind == "control":
            s["controls"][str(r["archive_id"])] = (
                None if r["status"] != "ok" else
                [{"period_days": pk["period_days"], "sde": pk["sde"]} for pk in r["periodic"]["peaks"] if passes(pk)])
            continue
        if r["status"] != "ok":
            s["failed"] += 1
            continue
        s["fingerprints"][fingerprint(r)] += 1
        good = [pk for pk in r["periodic"]["peaks"] if survives(r, pk)]
        if kind == "inject":
            inj = r["injection"]
            if inj["transits_with_data"] < 3 or inj["target_snr"] < design_snr:
                continue
            s["inject_n"] += 1
            s["inject_hit"] += any(abs(pk["period_days"] / inj["period_days"] - 1) <= 0.01 for pk in good)
        elif kind in NULL_KINDS:
            s["null_n"] += 1
            s["null_survive"] += bool(good)
        else:
            s["plain_n"] += 1
            for seg in r.get("segment_context", []):
                s["channel_share"][seg.get("channel")] += seg["t_end"] - seg["t_start"]
            for pk in good:
                if is_new(r, pk):
                    ev = events(pk)
                    s["candidates"].append({"kic": int(r["archive_id"]), "period_days": pk["period_days"],
                                            "events": ev, "channels": [channel_at(r, t) for t in ev]})
    return s


def _fire(rule, fired, why, **stat):
    return {"rule": rule, "fired": bool(fired), "why": why, **stat}


def _vs_baseline(k, n, K, N, alternative):
    """One-sided Fisher exact test of the chunk's k/n against the baseline's K/N counts. The baseline rate is
    itself a measurement, so treating it as exact (a plain binomial) fires on ordinary sampling differences:
    the R10 drill's clean chunk tripped S2 that way (2026-12-12)."""
    return float(fisher_exact([[k, n - k], [K, N - K]], alternative=alternative)[1])


def s1(s, base):
    n, k, p0 = s["inject_n"], s["inject_hit"], base["completeness"]
    if n and base.get("inject_n"):
        N = base["inject_n"]
        p = _vs_baseline(k, n, round(p0 * N), N, "less")
    else:
        p = float(binom.cdf(k, n, p0)) if n else 1.0
    return _fire("S1", p < ALPHA, f"{k}/{n} injections at SNR >= {base['design_snr']} recovered, "
                 f"baseline {p0:.2f}, p = {p:.2g}", p=p)


def s2(s, base):
    n, k, r0 = s["null_n"], s["null_survive"], base["null_survival_rate"]
    if n and k and base.get("null_n"):
        N = base["null_n"]
        p = _vs_baseline(k, n, round(r0 * N), N, "greater")
    else:
        p = float(binom.sf(k - 1, n, r0)) if n and k else 1.0
    return _fire("S2", p < ALPHA, f"{k}/{n} null curves survive vetting, budget {r0:.2g} per curve, p = {p:.2g}", p=p)


def _forecast(s, base):
    f = base["forecast_per_star"]
    return s["plain_n"] * f["real_new"], s["plain_n"] * (f["real_new"] + f["false_alarms"])


def s3(s, base):
    k = len(s["candidates"])
    _, expect = _forecast(s, base)
    p = float(poisson.sf(k - 1, expect)) if k else 1.0
    return _fire("S3", k > EXCESS_FACTOR * expect and p < ALPHA,
                 f"{k} new candidates against {expect:.2f} forecast, p = {p:.2g}", p=p, expected=expect)


def s4(s, base, history):
    real = sum(_forecast(h, base)[0] for h in history) + _forecast(s, base)[0]
    found = sum(len(h["candidates"]) for h in history) + len(s["candidates"])
    return _fire("S4", real >= YIELD_FLOOR_FORECAST and found == 0,
                 f"{found} new candidates so far against a cumulative real forecast of {real:.2f}", forecast=real)


def _shared_epochs(cands):
    ev = sorted((t, c["kic"]) for c in cands for t in c["events"])
    pairs = sum(1 for i, (t, k) in enumerate(ev) for t2, k2 in ev[i + 1:]
                if t2 - t <= SHARED_EPOCH_DAYS and k2 != k)
    if len(ev) < 2:
        return pairs, 1.0
    span = max(ev[-1][0] - ev[0][0], 1.0)
    expect = len(ev) * (len(ev) - 1) / 2 * 2 * SHARED_EPOCH_DAYS / span
    return pairs, float(poisson.sf(pairs - 1, expect)) if pairs else 1.0


def _aliases(cands):
    k = sum(any(abs(c["period_days"] / a - 1) <= ALIAS_TOL for a in ALIAS_PERIODS) for c in cands)
    return k, float(binom.sf(k - 1, len(cands), ALIAS_CHANCE)) if k else 1.0


def _channel_excess(s):
    # count candidate stars per channel, not events: one star's transits in the same season share a channel,
    # so counting events made a single star look like a cluster (R10 drill, 2026-12-12)
    counts = Counter(ch for c in s["candidates"] for ch in set(c["channels"]) if ch is not None)
    total = sum(counts.values())
    share = s["channel_share"]
    time = sum(share.values())
    worst = (None, 0, 1.0)
    for ch, k in counts.items():
        f = share.get(ch, 0) / time if time else 0
        p = float(binom.sf(k - 1, total, f)) * max(len(share), 1) if f else 0.0   # Bonferroni over channels
        if p < worst[2]:
            worst = (ch, k, min(p, 1.0))
    return worst


def s5(s, base):
    cands = s["candidates"]
    pairs, p_ep = _shared_epochs(cands)
    alias, p_al = _aliases(cands)
    ch, k_ch, p_ch = _channel_excess(s)
    hits = []
    if pairs >= MIN_CLUSTER and p_ep < ALPHA:
        hits.append(f"{pairs} transit-event pairs shared across stars (p = {p_ep:.2g})")
    if alias >= MIN_CLUSTER and p_al < ALPHA:
        hits.append(f"{alias}/{len(cands)} periods at a Kepler-year alias (p = {p_al:.2g})")
    if k_ch >= MIN_CLUSTER and p_ch < ALPHA:
        hits.append(f"channel {ch} holds {k_ch} candidate stars (p = {p_ch:.2g}, Bonferroni)")
    return _fire("S5", hits, "; ".join(hits) or "no clustering in epochs, aliases or channels")


def _same_peaks(ref, got):
    if got is None or len(ref) != len(got):
        return False
    for a in ref:
        if not any(abs(b["period_days"] / a["period_days"] - 1) <= DPERIOD_MAX and abs(b["sde"] - a["sde"]) <= DSDE_MAX
                   for b in got):
            return False
    return True


def s6(s, base):
    bad = sorted(kic for kic, ref in base["controls"].items() if not _same_peaks(ref, s["controls"].get(kic)))
    return _fire("S6", bad, f"{len(bad)}/{len(base['controls'])} controls differ from reference" +
                 (f": {', '.join(bad[:5])}" if bad else ""), controls=bad)


def s7(s, base, env=None):
    why = []
    prints = set(s["fingerprints"])
    if len(prints) > 1:
        why.append(f"{len(prints)} different search fingerprints inside the chunk")
    if prints - {base["fingerprint"]}:
        why.append("search settings or library versions differ from the frozen fingerprint")
    if env is not None and base.get("env") is not None and env != base["env"]:
        keys = sorted(k for k in set(env) | set(base["env"]) if env.get(k) != base["env"].get(k))
        why.append(f"environment differs in {', '.join(keys)}")
    return _fire("S7", why, "; ".join(why) or "environment and data products match the frozen fingerprint")


def check(chunk_dir, base, history=(), survives=_search_peak, is_new=_always_new):
    s = summarize(chunk_dir, base["design_snr"], survives, is_new)
    env_path = Path(chunk_dir) / "env.json"
    env = json.loads(env_path.read_text()) if env_path.exists() else None
    rules = [s1(s, base), s2(s, base), s3(s, base), s4(s, base, list(history)), s5(s, base), s6(s, base),
             s7(s, base, env)]
    return {"stop": any(r["fired"] for r in rules), "rules": rules, "summary": {
        k: (v if not isinstance(v, Counter) else dict(v)) for k, v in s.items() if k not in ("channel_share",)}}


def main(argv):
    base = json.loads(Path(argv[1]).read_text())
    history = json.loads(Path(argv[2]).read_text()) if len(argv) > 2 else []
    out = check(argv[0], base, history)
    for r in out["rules"]:
        print(f"{r['rule']} {'FIRED' if r['fired'] else 'ok   '} {r['why']}")
    return 2 if out["stop"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
