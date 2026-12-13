"""500-host selection engine (CW-EO-001 §4.2, CW-CR-001 Q4; method in docs/orders/HOSTS-500-SELECTION.md).

v1 applies the independent science review of v0 (docs/runs/SCIENCE-QUESTION-HOSTS-SELECTION.md).

Order of operations, fixed in code so that it cannot drift:
1. eligibility: parent roster minus named exclusion lists, every rejection reason kept;
2. the random comparison arm is drawn FIRST from the eligible pool, by a seeded hash,
   before any score is computed (so the arm cannot depend on the scores);
3. the remaining eligible stars are ranked by a weighted mean of rank percentiles over
   pre-existing metadata (bounded components);
4. ties broken by a seeded hash; the top stars fill the ranked arm;
5. both arms are put in seeded order and dealt into the predetermined blocks;
6. the mandatory audit: concentration (tie-aware), leave-one-component-out stability,
   rank correlations, a CDPP+TESS joint overlap, missingness and descriptive tables.
   The audit is diagnostic: it never changes the selection.

All randomness is SHA-256 of "<seed>|<purpose>|<kic>", so results do not depend on the
numpy or Python version and reproduce byte-identically from the committed seed.
There is no override or exception parameter: a star enters only through these steps.
The window and TESS functions read cadence timestamps and quality metadata only, never flux.
"""

import argparse
import hashlib
import itertools
import json
import math
from pathlib import Path

import numpy as np

SCHEMA = "coldworlds.host-selection.v1"
SEED = "CW-HOSTS500-v0-2026-12-13"  # committed with v0; kept unchanged in v1 (review §6)

# direction: +1 higher is better; cap: values above are treated as the cap before percentiles.
COMPONENTS = {
    "multiplicity": {"direction": +1, "weight": 0.20, "cap": 3},
    "cdpp_long_ppm": {"direction": -1, "weight": 0.30},
    "kepler_window3": {"direction": +1, "weight": 0.35},
    "tess_followup": {"direction": +1, "weight": 0.15},
}
PRINCIPAL = ("multiplicity", "cdpp_long_ppm", "kepler_window3")  # 5% missingness trigger
OPTIONAL = ("tess_followup",)  # 10% trigger
JOINT_BRIGHTNESS = ("cdpp_long_ppm", "tess_followup")

# CW-CR-001 Q4.4: (ranked, random) per production block.
BLOCKS = [(40, 10), (80, 20), (80, 20), (80, 20), (80, 20), (40, 10)]
SCORE_DECIMALS = 12

# Frozen observing-window convention (review §3).
PERIOD_MIN, PERIOD_MAX, N_PERIODS, N_PHASES = 300.0, 730.0, 44, 240
BANDS = ((300.0, 450.0), (450.0, 600.0), (600.0, 730.0))
REF_DURATION_D = 0.5        # 12 h reference transit
KEPLER_CADENCE_D = 0.020434  # 29.4 min long cadence
MIN_COVERED_FRACTION = 0.5   # a transit counts as observed if >= half its in-transit cadences are usable
MIN_TRANSITS = 3
TESS_MIN_SNR = 7.0           # per-event detectability of the 1,000 ppm, 12 h reference event

# Review thresholds (engineering judgements, preregistered; they flag, never act).
CONCENTRATION_LEVELS = ((0.60, "acceptable"), (0.75, "investigate"), (0.85, "material concern"))
LOO_REPLACEMENT_FLAG = 0.40
MISSING_PRINCIPAL, MISSING_OPTIONAL, MISSING_RATIO, MISSING_ABS = 0.05, 0.10, 2.0, 0.02


def hkey(seed, purpose, kic):
    return hashlib.sha256(f"{seed}|{purpose}|{int(kic)}".encode()).hexdigest()


def seeded_order(ids, seed, purpose):
    return sorted(ids, key=lambda k: (hkey(seed, purpose, k), int(k)))


# ---------------------------------------------------------------- observing windows

def period_grid():
    return np.exp(np.linspace(math.log(PERIOD_MIN), math.log(PERIOD_MAX), N_PERIODS))


def _observed(times, centres, duration=REF_DURATION_D, cadence=KEPLER_CADENCE_D,
              min_frac=MIN_COVERED_FRACTION):
    """Boolean per centre: enough usable cadences inside the transit window."""
    lo = np.searchsorted(times, centres - duration / 2, side="left")
    hi = np.searchsorted(times, centres + duration / 2, side="right")
    return (hi - lo) >= min_frac * duration / cadence


def kepler_window(times):
    """times: sorted usable long-cadence timestamps (days). Returns (score, bands, K, periods, t0s).

    K[i, j] is True when period i at phase j gives >= 3 observed transits. Phases are uniform
    over one period starting at the first timestamp; score is the log-uniform period average."""
    times = np.asarray(times, dtype=float)
    periods = period_grid()
    K = np.zeros((N_PERIODS, N_PHASES), dtype=bool)
    t0s = np.zeros((N_PERIODS, N_PHASES))
    if times.size == 0:
        return 0.0, {f"{a:.0f}-{b:.0f}": 0.0 for a, b in BANDS}, K, periods, t0s
    start, end = times[0], times[-1]
    for i, p in enumerate(periods):
        t0 = start + (np.arange(N_PHASES) + 0.5) / N_PHASES * p
        t0s[i] = t0
        nmax = int((end - start) / p) + 2
        centres = t0[:, None] + p * np.arange(nmax)[None, :]
        obs = _observed(times, centres.ravel()).reshape(centres.shape) & (centres <= end)
        K[i] = obs.sum(axis=1) >= MIN_TRANSITS
    frac = K.mean(axis=1)
    bands = {f"{a:.0f}-{b:.0f}": float(round(frac[(periods >= a) & (periods <= b)].mean(), 6))
             for a, b in BANDS}
    return float(round(frac.mean(), 6)), bands, K, periods, t0s


def tess_followup(K, periods, t0s, segments):
    """Conditional probability of a usable later transit, given the Kepler three-transit window.

    segments: list of (start, end, ref_snr) for usable TESS data on the Kepler timebase, one per
    sector after removing duplicate SPOC/FFI products; ref_snr is the per-event SNR of the
    reference event. None = coverage unknown (missing); [] = verified no usable coverage (0.0).
    A star with no Kepler window gets 0.0 (no discovery there to follow up)."""
    if segments is None:
        return None
    if not K.any() or not segments:
        return 0.0
    hit = np.zeros_like(K)
    for start, end, snr in segments:
        if snr < TESS_MIN_SNR:
            continue
        lo, hi = start + REF_DURATION_D / 2, end - REF_DURATION_D / 2
        if hi <= lo:
            continue
        # some k with t0 + kP in [lo, hi]  <=>  ceil((lo - t0)/P) <= floor((hi - t0)/P)
        p = periods[:, None]
        hit |= np.ceil((lo - t0s) / p) <= np.floor((hi - t0s) / p)
    return float(round((hit & K).sum() / K.sum(), 6))


# ---------------------------------------------------------------- selection core

def eligibility(parent_ids, exclusions):
    """exclusions: {reason: iterable of KIC}. Returns (eligible sorted list, {kic: [reasons]})."""
    parent = sorted({int(k) for k in parent_ids})
    sets = {reason: {int(k) for k in ids} for reason, ids in exclusions.items()}
    rejected = {}
    for kic in parent:
        reasons = sorted(r for r, s in sets.items() if kic in s)
        if reasons:
            rejected[kic] = reasons
    return [k for k in parent if k not in rejected], rejected


def percentiles(values, direction):
    """Mid-rank percentile in (0, 1) among non-missing values; better = higher. None stays None."""
    present = sorted((v * direction, k) for k, v in values.items() if v is not None)
    n = len(present)
    out = {k: None for k in values}
    i = 0
    while i < n:
        j = i
        while j + 1 < n and present[j + 1][0] == present[i][0]:
            j += 1
        for t in range(i, j + 1):
            out[present[t][1]] = ((i + j) / 2.0 + 0.5) / n
        i = j + 1
    return out


def component_value(features, kic, name, comp):
    v = features.get(kic, {}).get(name)
    if v is not None and "cap" in comp:
        v = min(v, comp["cap"])
    return v


def score_pool(pool, features, components=COMPONENTS):
    """Weighted mean of percentiles. Missing (None): neutral 0.5, flagged. A verified zero is a value."""
    total_w = sum(c["weight"] for c in components.values())
    pct = {name: percentiles({k: component_value(features, k, name, c) for k in pool}, c["direction"])
           for name, c in components.items()}
    rows = {}
    for k in pool:
        parts, missing, s = {}, [], 0.0
        for name, comp in components.items():
            p = pct[name][k]
            if p is None:
                missing.append(name)
                p = 0.5
            parts[name] = round(p, SCORE_DECIMALS)
            s += comp["weight"] * p
        rows[k] = {"score": round(s / total_w, SCORE_DECIMALS), "percentiles": parts, "missing": missing}
    return rows


def rank(pool, rows, seed, n, key="score"):
    get = (lambda k: rows[k][key]) if key == "score" else key
    return sorted(pool, key=lambda k: (-get(k), hkey(seed, "tie", k), k))[:n]


def arm_sizes(n_eligible, n_total=500, n_random=100):
    """Full sample if possible; on a shortfall keep the 1:4 ratio and report it."""
    if n_eligible >= n_total:
        return n_total - n_random, n_random, 0
    rnd = n_eligible * n_random // n_total
    return n_eligible - rnd, rnd, n_total - n_eligible


def shortfall_plan(n_ranked, n_rand):
    """Same block skeleton, filled in order until each arm runs out."""
    plan, r, q = [], n_ranked, n_rand
    for nr, nq in BLOCKS:
        a, b = min(nr, r), min(nq, q)
        plan.append((a, b))
        r, q = r - a, q - b
    if r or q:
        plan[-1] = (plan[-1][0] + r, plan[-1][1] + q)
    return plan


def deal_blocks(ranked, random_arm, seed, plan=BLOCKS):
    r_q = seeded_order(ranked, seed, "ranked-order")
    q_q = seeded_order(random_arm, seed, "random-order")
    blocks = []
    for i, (nr, nq) in enumerate(plan, 1):
        take_r, r_q = r_q[:nr], r_q[nr:]
        take_q, q_q = q_q[:nq], q_q[nq:]
        if not take_r and not take_q:
            break
        ranked_set = set(take_r)
        members = seeded_order(take_r + take_q, seed, f"block-{i}")
        blocks.append({"block": i, "ranked": len(take_r), "random": len(take_q),
                       "order": [{"kic": k, "arm": "ranked" if k in ranked_set else "random"}
                                 for k in members]})
    if r_q or q_q:
        raise ValueError(f"{len(r_q) + len(q_q)} selected stars were not dealt into blocks")
    return blocks


# ---------------------------------------------------------------- audit (diagnostic only)

def level(x):
    for bound, name in CONCENTRATION_LEVELS:
        if x < bound:
            return name
    return "strong objection"


def concentration(pool, rows, ranked, seed, components=COMPONENTS):
    """Per component: seeded component-only overlap with the ranked arm, plus the expected,
    minimum and maximum overlap over all ways of filling the tie at the top-N boundary."""
    n, chosen, out = len(ranked), set(ranked), {}
    if not n:
        return out
    for name in components:
        pc = {k: rows[k]["percentiles"][name] for k in pool}
        top = rank(pool, rows, seed, n, key=lambda k, pc=pc: pc[k])
        cut = pc[top[-1]]
        above = {k for k in pool if pc[k] > cut}
        tie = {k for k in pool if pc[k] == cut}
        need, a, g = n - len(above), len(chosen & above), len(chosen & tie)
        out[name] = {
            "seeded": round(len(chosen & set(top)) / n, 6),
            "expected": round((a + need * g / len(tie)) / n, 6),
            "min": round((a + max(0, need - (len(tie) - g))) / n, 6),
            "max": round((a + min(need, g)) / n, 6),
            "boundary_tie": len(tie),
        }
        out[name]["level"] = level(out[name]["max"])
    return out


def enrichment(pool, ranked, features, column, cap=None):
    """Share of the ranked arm per category over the category's share of the ranking pool."""
    def cat(k):
        v = features.get(k, {}).get(column)
        if v is None:
            return "missing"
        return str(min(v, cap)) if cap is not None else str(v)
    pool_c = {}
    for k in pool:
        pool_c[cat(k)] = pool_c.get(cat(k), 0) + 1
    ranked_c = {}
    for k in ranked:
        ranked_c[cat(k)] = ranked_c.get(cat(k), 0) + 1
    out = {}
    for c in sorted(pool_c):
        ps, rs = pool_c[c] / len(pool), ranked_c.get(c, 0) / max(1, len(ranked))
        out[c] = {"pool": pool_c[c], "ranked": ranked_c.get(c, 0), "enrichment": round(rs / ps, 4)}
    return out


def leave_one_out(pool, features, ranked, seed, components=COMPONENTS):
    n, chosen, out = len(ranked), set(ranked), {}
    for name in components:
        sub = {k: v for k, v in components.items() if k != name}
        alt = rank(pool, score_pool(pool, features, sub), seed, n)
        frac = round(len(set(alt) - chosen) / n, 6) if n else None
        out[name] = {"replaced": frac, "flag": bool(frac is not None and frac > LOO_REPLACEMENT_FLAG)}
    return out


def spearman(pool, features, components=COMPONENTS):
    out = {}
    for a, b in itertools.combinations(components, 2):
        pairs = [(component_value(features, k, a, components[a]), component_value(features, k, b, components[b]))
                 for k in pool]
        pairs = [(x, y) for x, y in pairs if x is not None and y is not None]
        if len(pairs) < 3:
            out[f"{a}~{b}"] = None
            continue
        ra = percentiles({i: x for i, (x, _) in enumerate(pairs)}, 1)
        rb = percentiles({i: y for i, (_, y) in enumerate(pairs)}, 1)
        x, y = np.array([ra[i] for i in range(len(pairs))]), np.array([rb[i] for i in range(len(pairs))])
        sx, sy = x.std(), y.std()
        out[f"{a}~{b}"] = None if sx == 0 or sy == 0 else round(float(((x - x.mean()) * (y - y.mean())).mean() / (sx * sy)), 4)
    return out


def missingness(groups, features, components=COMPONENTS):
    def miss(k, name):
        return component_value(features, k, name, components[name]) is None
    out = {}
    for g, ids in groups.items():
        n = max(1, len(ids))
        combos = {}
        for k in ids:
            key = "+".join(c for c in components if miss(k, c)) or "none"
            combos[key] = combos.get(key, 0) + 1
        out[g] = {"rates": {c: round(sum(miss(k, c) for k in ids) / n, 6) for c in components},
                  "combinations": dict(sorted(combos.items()))}
    triggers = []
    for c in components:
        bar = MISSING_PRINCIPAL if c in PRINCIPAL else MISSING_OPTIONAL
        for g in ("eligible", "ranking_pool"):
            if out[g]["rates"][c] > bar:
                triggers.append(f"{c}: {g} missingness {out[g]['rates'][c]:.3f} > {bar}")
        r, p = out["ranked"]["rates"][c], out["ranking_pool"]["rates"][c]
        if r > MISSING_RATIO * p and r - p > MISSING_ABS:
            triggers.append(f"{c}: ranked-arm missingness {r:.3f} vs pool {p:.3f}")
    out["review_triggers"] = triggers
    return out


def describe(ids, features, numeric, categorical):
    """Descriptive only, never a quota (CW-CR-001 Q4.2)."""
    out = {"numeric": {}, "categorical": {}}
    for col in numeric:
        vals = sorted(features.get(k, {}).get(col) for k in ids if features.get(k, {}).get(col) is not None)
        if not vals:
            out["numeric"][col] = {"n": 0, "missing": len(ids)}
            continue
        q = lambda f: vals[min(len(vals) - 1, int(f * (len(vals) - 1) + 0.5))]
        out["numeric"][col] = {"n": len(vals), "missing": len(ids) - len(vals),
                               "p10": q(0.1), "p50": q(0.5), "p90": q(0.9)}
    for col in categorical:
        counts = {}
        for k in ids:
            v = features.get(k, {}).get(col)
            counts[str(v) if v is not None else "missing"] = counts.get(str(v) if v is not None else "missing", 0) + 1
        out["categorical"][col] = dict(sorted(counts.items()))
    return out


# Frozen audit columns (review §6: the audit is mandatory in production).
DESCRIBE_NUMERIC = ("kepmag", "radius", "cdpp_long_ppm", "kepler_window3", "window_300_450",
                    "window_450_600", "window_600_730", "tess_followup")
DESCRIBE_CATEGORICAL = ("multiplicity", "exposure_class", "detector_history")


def select(parent_ids, exclusions, features, seed=SEED, n_total=500, n_random=100,
           components=COMPONENTS):
    eligible, rejected = eligibility(parent_ids, exclusions)
    n_ranked, n_rand, shortfall = arm_sizes(len(eligible), n_total, n_random)
    # Step 2: random arm first. No score exists yet.
    random_arm = sorted(seeded_order(eligible, seed, "random")[:n_rand])
    taken = set(random_arm)
    pool = [k for k in eligible if k not in taken]
    rows = score_pool(pool, features, components)
    ranked = rank(pool, rows, seed, n_ranked)
    blocks = deal_blocks(ranked, random_arm, seed, shortfall_plan(n_ranked, n_rand) if shortfall else BLOCKS)
    joint = {k: v for k, v in components.items() if k in JOINT_BRIGHTNESS}
    joint_top = rank(pool, score_pool(pool, features, joint), seed, n_ranked)
    groups = {"eligible": eligible, "ranking_pool": pool, "ranked": ranked, "random": random_arm}
    return {
        "schema": SCHEMA,
        "seed": seed,
        "components": components,
        "counts": {"parent": len({int(k) for k in parent_ids}), "rejected": len(rejected),
                   "eligible": len(eligible), "ranked": len(ranked), "random": len(random_arm),
                   "shortfall": shortfall},
        "rejections": {str(k): v for k, v in rejected.items()},
        "random_arm": random_arm,
        "ranked_arm": [{"kic": k, "rank": i + 1, **rows[k]} for i, k in enumerate(ranked)],
        "blocks": blocks,
        "audit": {
            "note": "diagnostic only: never used to change weights or the roster after execution",
            "concentration": concentration(pool, rows, ranked, seed, components),
            "independent_overlap_reference": round(n_ranked / len(pool), 6) if pool else None,
            "enrichment": {"multiplicity": enrichment(pool, ranked, features, "multiplicity", cap=3),
                           "exposure_class": enrichment(pool, ranked, features, "exposure_class"),
                           "detector_history": enrichment(pool, ranked, features, "detector_history")},
            "leave_one_out": leave_one_out(pool, features, ranked, seed, components),
            "spearman": spearman(pool, features, components),
            "joint_cdpp_tess_overlap": round(len(set(joint_top) & set(ranked)) / max(1, len(ranked)), 6),
            "missingness": missingness(groups, features, components),
            "describe": {g: describe(ids, features, DESCRIBE_NUMERIC, DESCRIBE_CATEGORICAL)
                         for g, ids in groups.items()},
        },
    }


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":")) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("inputs", help="JSON: {parent_ids, exclusions: {reason: [kic]}, features: {kic: {...}}}")
    ap.add_argument("--seed", default=SEED)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    raw = Path(a.inputs).read_bytes()
    data = json.loads(raw)
    feats = {int(k): v for k, v in data["features"].items()}
    res = select(data["parent_ids"], data["exclusions"], feats, a.seed)
    res["inputs_sha256"] = hashlib.sha256(raw).hexdigest()
    Path(a.out).write_text(canonical(res))
    print(json.dumps(res["counts"]))


if __name__ == "__main__":
    main()
