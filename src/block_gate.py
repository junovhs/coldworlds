"""HOSTS-500 per-block §10.2 gate scorer (CW-CR-005, CW-CR-006).

Verifies a completed block's DONE seal, scores its embedded liveness controls (>= 80% bar),
vets all production plain receipts under frozen vetting-v1-rule-1 + DEC-25 + novelty, checks
CW-CR-004 artifact-surge tripwires, and writes block-<B>-summary.json. Exits 0 on PASS, 1 on HALT.

  python -m src.block_gate BLOCK_NUM BLOCK_DIR CONTROLS_JSON OUT_JSON
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

from src.novelty import load as load_nov, match as match_nov
from src.transit_consistency import passes
from src.vetting_rule import decide
from src.vetting_v1 import features

V1_RULE = "docs/reports/CAL-V/vetting-v1-rule-1.json"
SELECTION = "docs/reports/HOSTS-500/selection-frozen.json"
NOVELTY = "controls/novelty/catalog.json"


def _is_recurring_var(receipt, peak, tol=0.01):
    """True if the same period (+/-1%) reappears on >= 3 passes (known stellar variability class)."""
    p0 = peak["period_days"]
    hits = sum(1 for pk in receipt["periodic"]["peaks"]
               if abs(pk["period_days"] / p0 - 1) <= tol)
    return hits >= 3


def score_block(block_num, block_dir, controls_json, selection_path=SELECTION,
                rule_path=V1_RULE, novelty_path=NOVELTY):
    bdir = Path(block_dir)
    done_path = bdir / "DONE"
    problems = []
    if not done_path.exists():
        return {"block": block_num, "pass": False, "problems": ["missing DONE seal"]}
    done = json.loads(done_path.read_text())
    if done.get("worker_exit") != 0 or done.get("bad") or done.get("failed_logs"):
        problems.append(f"seal unhealthy: exit={done.get('worker_exit')} bad={len(done.get('bad', []))} failed_logs={len(done.get('failed_logs', []))}")
    bad_sha = 0
    for k, exp in done.get("receipts", {}).items():
        p = bdir / f"{k}.json"
        if not p.exists() or hashlib.sha256(p.read_bytes()).hexdigest() != exp:
            bad_sha += 1
    if bad_sha:
        problems.append(f"{bad_sha} receipt SHA-256 mismatches")

    # Controls
    c_doc = json.loads(Path(controls_json).read_text())
    blk_controls = c_doc["blocks"][str(block_num)]["controls"]
    min_rec = c_doc["blocks"][str(block_num)]["pass_bar_min_recovered"]
    th_v1 = json.loads(Path(rule_path).read_text())["thresholds"]

    ctrl_rows = []
    ctrl_rec = 0
    ctrl_locked = 0
    for c in blk_controls:
        kic = int(c["kic"])
        p = bdir / "inject" / f"{kic}.json"
        if not p.exists():
            problems.append(f"missing control inject/{kic}.json")
            continue
        r = json.loads(p.read_text())
        inj_p = r["injection"]["period_days"]
        all_pks = r["periodic"]["peaks"]
        pks = [pk for pk in all_pks if passes(pk)]
        hit = [pk for pk in pks if abs(pk["period_days"] / inj_p - 1) <= 0.01]
        # CW-CR-007: locked ONLY if missed AND all 6 TLS passes were consumed by a recurring < 50 d signal
        is_locked = False
        if hit:
            ctrl_rec += 1
        elif len(all_pks) >= 6 and all(pk["period_days"] < 50.0 for pk in all_pks):
            is_locked = True
            ctrl_locked += 1
        ctrl_rows.append({"kic": kic, "arm": c["arm"], "period_days": round(inj_p, 2),
                          "band": c["band"], "recovered": bool(hit), "locked_lt50d": is_locked,
                          "vet": [decide(features(r, pk), th_v1) for pk in hit]})

    # CW-CR-007 liveness bar: primary >= 80% overall OR >= 80% on unlocked with <= 3 locked (<= 1 in 5-ctrl block)
    n_ctrl = len(blk_controls)
    max_locked = 3 if n_ctrl >= 10 else 1
    unlocked_total = n_ctrl - ctrl_locked
    primary_ok = ctrl_rec >= min_rec
    unlocked_ok = (ctrl_locked <= max_locked) and (unlocked_total > 0) and (ctrl_rec * 5 >= 4 * unlocked_total)
    if not (primary_ok or unlocked_ok):
        problems.append(
            f"liveness controls failed CW-CR-007 bar: {ctrl_rec}/{n_ctrl} overall "
            f"(unlocked {ctrl_rec}/{unlocked_total}, locked {ctrl_locked}/{max_locked})"
        )

    # Production hosts
    sel = json.loads(Path(selection_path).read_text())
    blk_order = sel["blocks"][block_num - 1]["order"]
    nov_cat = load_nov(novelty_path)
    counts = {arm: {"ok": 0, "non_ok": 0, "A_known": 0, "A_novel": 0, "B_known": 0, "B_novel": 0,
                    "C_pairs": 0, "vetoed": 0}
              for arm in ("ranked", "random")}
    novel_peaks = []
    unexplained_a_stars, unexplained_b_stars = set(), set()

    for e in blk_order:
        kic, arm = int(e["kic"]), e["arm"]
        p = bdir / "plain" / f"{kic}.json"
        if not p.exists():
            counts[arm]["non_ok"] += 1
            problems.append(f"missing plain/{kic}.json")
            continue
        r = json.loads(p.read_text())
        if r.get("status") != "ok":
            counts[arm]["non_ok"] += 1
            continue
        counts[arm]["ok"] += 1
        for pk in r["periodic"]["peaks"]:
            wins = pk.get("windows") or []
            with_data = sum(1 for w in wins if w.get("cadences", 0) > 0)
            if not passes(pk):
                if with_data == 2:
                    counts[arm]["C_pairs"] += 1
                continue
            f = features(r, pk)
            lst = decide(f, th_v1)
            if lst == "veto":
                counts[arm]["vetoed"] += 1
                continue
            epochs = [w["epoch"] for w in wins if w.get("cadences", 0) > 0]
            nv = match_nov(kic, epochs, nov_cat)
            is_known = nv["status"] == "known"
            q = "A" if lst == "main" else "B"
            counts[arm][f"{q}_known" if is_known else f"{q}_novel"] += 1
            if not is_known:
                rec_var = _is_recurring_var(r, pk)
                novel_peaks.append({
                    "kic": kic, "arm": arm, "queue": q, "pass": pk["iteration"] + 1,
                    "period_days": round(pk["period_days"], 3), "sde": round(pk["sde"], 2),
                    "n_good": f["n_good"], "novelty": nv["status"], "nov_entry": nv.get("entry"),
                    "recurring_variability": rec_var,
                })
                if not rec_var:
                    if q == "A":
                        unexplained_a_stars.add(kic)
                    else:
                        unexplained_b_stars.add(kic)

    # Failure rate tripwire (> 2%)
    n_hosts = len(blk_order)
    n_fail = sum(counts[a]["non_ok"] for a in counts)
    if n_fail > max(1, int(0.02 * n_hosts)):
        problems.append(f"failure rate {n_fail}/{n_hosts} > 2%")

    # Artifact-surge tripwire scaled to block size (CW-CR-004 / CW-CR-005: 50-host bar is >=3 A or >=6 B;
    # 100-host bar is >=5 A or >=10 B)
    max_a = 5 if n_hosts >= 100 else 3
    max_b = 10 if n_hosts >= 100 else 6
    if len(unexplained_a_stars) >= max_a:
        problems.append(f"artifact surge: {len(unexplained_a_stars)} unexplained non-recurring Queue A stars (>= {max_a})")
    if len(unexplained_b_stars) >= max_b:
        problems.append(f"artifact surge: {len(unexplained_b_stars)} unexplained Queue B stars (>= {max_b})")

    return {
        "block": block_num,
        "pass": len(problems) == 0,
        "problems": problems,
        "seal_valid": done.get("valid"),
        "seal_jobs": done.get("jobs"),
        "controls_recovered": ctrl_rec,
        "controls_total": len(blk_controls),
        "controls_min_bar": min_rec,
        "controls": ctrl_rows,
        "counts_by_arm": counts,
        "unexplained_non_recurring_A_stars": sorted(unexplained_a_stars),
        "unexplained_B_stars": sorted(unexplained_b_stars),
        "novel_peaks": novel_peaks,
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("block", type=int)
    ap.add_argument("block_dir")
    ap.add_argument("controls_json")
    ap.add_argument("out_json")
    a = ap.parse_args(argv)
    res = score_block(a.block, a.block_dir, a.controls_json)
    Path(a.out_json).write_text(json.dumps(res, indent=2) + "\n")
    print(json.dumps({k: res[k] for k in ("block", "pass", "problems", "controls_recovered",
                                          "controls_total", "unexplained_non_recurring_A_stars",
                                          "unexplained_B_stars")}, indent=1))
    return 0 if res["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
