"""500-host selection engine (CW-EO-001 §4.2, CW-CR-001 Q4; method in docs/orders/HOSTS-500-SELECTION.md).

Order of operations, fixed in code so that it cannot drift:
1. eligibility: parent roster minus named exclusion lists, every rejection reason kept;
2. the random comparison arm is drawn FIRST from the eligible pool, by a seeded hash,
   before any score is computed (so the arm cannot depend on the scores);
3. the remaining eligible stars are ranked by a weighted mean of rank percentiles over
   pre-existing metadata (bounded components, so no single feature can decide alone);
4. ties broken by a seeded hash; the top stars fill the ranked arm;
5. both arms are put in seeded order and dealt into the predetermined blocks.

All randomness is SHA-256 of "<seed>|<purpose>|<kic>", so results do not depend on the
numpy or Python version and reproduce byte-identically from the committed seed.
There is no override or exception parameter: a star enters only through these steps.
The code never reads light curves, search outputs or event archives.
"""

import argparse
import hashlib
import json
from pathlib import Path

SCHEMA = "coldworlds.host-selection.v0"

# Proposed v0 components (direction: +1 higher is better, -1 lower is better). Weights are
# the proposal under review, not a frozen choice.
COMPONENTS = {
    "multiplicity": {"direction": +1, "weight": 0.25},
    "cdpp_long_ppm": {"direction": -1, "weight": 0.25},
    "useful_quarters": {"direction": +1, "weight": 0.25},
    "tess_sensitivity": {"direction": +1, "weight": 0.25},
}

# CW-CR-001 Q4.4: (ranked, random) per production block.
BLOCKS = [(40, 10), (80, 20), (80, 20), (80, 20), (80, 20), (40, 10)]
SCORE_DECIMALS = 12  # scores are rounded before comparison so float noise can't reorder stars


def hkey(seed, purpose, kic):
    return hashlib.sha256(f"{seed}|{purpose}|{int(kic)}".encode()).hexdigest()


def seeded_order(ids, seed, purpose):
    return sorted(ids, key=lambda k: (hkey(seed, purpose, k), int(k)))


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
        mid = (i + j) / 2.0
        for t in range(i, j + 1):
            out[present[t][1]] = (mid + 0.5) / n
        i = j + 1
    return out


def score_pool(pool, features, components=COMPONENTS):
    """Weighted mean of percentiles. Missing value policy: the neutral percentile 0.5, flagged."""
    total_w = sum(c["weight"] for c in components.values())
    pct = {}
    for name, comp in components.items():
        vals = {k: features.get(k, {}).get(name) for k in pool}
        pct[name] = percentiles(vals, comp["direction"])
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


def arm_sizes(n_eligible, n_total=500, n_random=100):
    """Full sample if possible; on a shortfall keep the 1:4 ratio and report it."""
    if n_eligible >= n_total:
        return n_total - n_random, n_random, 0
    rnd = n_eligible * n_random // n_total
    return n_eligible - rnd, rnd, n_total - n_eligible


def deal_blocks(ranked, random_arm, seed, plan=BLOCKS):
    r_q = seeded_order(ranked, seed, "ranked-order")
    q_q = seeded_order(random_arm, seed, "random-order")
    blocks = []
    for i, (nr, nq) in enumerate(plan, 1):
        take_r, r_q = r_q[:nr], r_q[nr:]
        take_q, q_q = q_q[:nq], q_q[nq:]
        if not take_r and not take_q:
            break
        members = seeded_order(take_r + take_q, seed, f"block-{i}")
        blocks.append({"block": i, "ranked": len(take_r), "random": len(take_q),
                       "order": [{"kic": k, "arm": "ranked" if k in set(take_r) else "random"}
                                 for k in members]})
    leftover = r_q + q_q
    if leftover:  # shortfall plans can't leave stars over; a full plan uses exactly 400 + 100
        raise ValueError(f"{len(leftover)} selected stars were not dealt into blocks")
    return blocks


def concentration(pool_rows, ranked, components=COMPONENTS):
    """For each component, the share of the ranked arm that is also in that component's own
    top-N of the ranking pool. Near 1.0 means one feature alone nearly decides the sample."""
    n = len(ranked)
    chosen = set(ranked)
    out = {}
    for name in components:
        top = sorted(pool_rows, key=lambda k: (-pool_rows[k]["percentiles"][name], k))[:n]
        out[name] = round(len(chosen & set(top)) / n, 6) if n else None
    return out


def describe(ids, features, columns):
    """Diagnostic quantiles per column (CW-CR-001 Q4.2): descriptive only, never a quota."""
    out = {}
    for col in columns:
        vals = sorted(features.get(k, {}).get(col) for k in ids
                      if features.get(k, {}).get(col) is not None)
        if not vals:
            out[col] = {"n": 0, "missing": len(ids)}
            continue
        q = lambda f: vals[min(len(vals) - 1, int(f * (len(vals) - 1) + 0.5))]
        out[col] = {"n": len(vals), "missing": len(ids) - len(vals),
                    "p10": q(0.1), "p50": q(0.5), "p90": q(0.9)}
    return out


def select(parent_ids, exclusions, features, seed, n_total=500, n_random=100,
           components=COMPONENTS, describe_columns=()):
    eligible, rejected = eligibility(parent_ids, exclusions)
    n_ranked, n_rand, shortfall = arm_sizes(len(eligible), n_total, n_random)
    # Step 2: random arm first. No score exists yet.
    random_arm = sorted(seeded_order(eligible, seed, "random")[:n_rand])
    taken = set(random_arm)
    pool = [k for k in eligible if k not in taken]
    rows = score_pool(pool, features, components)
    order = sorted(pool, key=lambda k: (-rows[k]["score"], hkey(seed, "tie", k), k))
    ranked = order[:n_ranked]
    plan = BLOCKS
    if shortfall:
        plan = shortfall_plan(n_ranked, n_rand)
    blocks = deal_blocks(ranked, random_arm, seed, plan)
    cols = list(describe_columns)
    return {
        "schema": SCHEMA,
        "seed": seed,
        "components": components,
        "counts": {"parent": len(set(map(int, parent_ids))), "rejected": len(rejected),
                   "eligible": len(eligible), "ranked": len(ranked), "random": len(random_arm),
                   "shortfall": shortfall},
        "rejections": {str(k): v for k, v in rejected.items()},
        "random_arm": random_arm,
        "ranked_arm": [{"kic": k, "rank": i + 1, **rows[k]} for i, k in enumerate(ranked)],
        "missing_value_counts": {c: sum(c in rows[k]["missing"] for k in ranked) for c in components},
        "concentration": concentration(rows, ranked, components),
        "describe": {"eligible": describe(eligible, features, cols),
                     "ranked": describe(ranked, features, cols),
                     "random": describe(random_arm, features, cols)},
        "blocks": blocks,
    }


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


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":")) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("inputs", help="JSON: {parent_ids, exclusions: {reason: [kic]}, features: {kic: {...}}}")
    ap.add_argument("--seed", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--describe", nargs="*", default=[])
    a = ap.parse_args()
    raw = Path(a.inputs).read_bytes()
    data = json.loads(raw)
    feats = {int(k): v for k, v in data["features"].items()}
    res = select(data["parent_ids"], data["exclusions"], feats, a.seed, describe_columns=a.describe)
    res["inputs_sha256"] = hashlib.sha256(raw).hexdigest()
    Path(a.out).write_text(canonical(res))
    print(json.dumps(res["counts"]))


if __name__ == "__main__":
    main()
