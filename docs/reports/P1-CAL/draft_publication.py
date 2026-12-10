"""Create a science-first report only from verified sealed P1-CAL evidence."""
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sys


def load(p):
    return json.loads(p.read_bytes())


def write(p,v):
    p.write_text(json.dumps(v,indent=2,allow_nan=False)+"\n")


def ratio(d):
    return f"{d['count']}/{d['total']} ({d['fraction']:.1%})" if d["total"] else "no trials"


def bounds(d):
    return "undefined" if not d["ci95"] else f"{d['ci95'][0]:.2%}–{d['ci95'][1]:.2%}"


def publish(root):
    out=root/"docs/reports/P1-CAL"
    audit, stats=(load(out/f) for f in ("verification.json","statistics.json"))
    if not (audit["sealed"] and stats["verified_sealed"] == audit["seal_sha256"]
            and stats["bundle_sha256"] == audit["bundle_sha256"]):
        raise ValueError("Final evidence is not tied to a verified seal")
    all_=stats["all_completed"]; qualified=stats["at_least_eight_quarters"]
    recovered,pool,big=(all_[f] for f in ("completeness","pool","big_observed_injections"))
    fixed=stats["flipped_first_pass_only"]["fixed_dec14"]
    short=audit["below_eight"]; checks=stats["run_plan_criteria_all_completed"]
    modes={k:sum(r["recovered_by"]==k for r in audit["injections"]) for k in ("periodic","paired_dips","single_dip")}
    verdict="; ".join(k.replace("_"," ")+(": yes" if v else ": no") for k,v in checks.items())
    n=stats["completed_over_enrolled"]
    title=f"The search found {recovered['count']} of {recovered['total']} practice planets"
    detail=f"We planted artificial dips in real Kepler records to see what the search misses. It found {recovered['count']} of {recovered['total']} signals. Separately, {pool['count']} unmodified records need a closer look. None is a discovery."
    rel="docs/reports/P1-CAL/index.md"
    (root/rel).write_text(f"""# {title}

{detail}

The first chart shows which kinds of dips were easier to find. The second asks a different question: what still triggers the search when we turn dips into bumps? That test ran only the first pass, so it does not tell us how often the full search gets fooled.

![Recovery by depth and orbit length. Each point has a 95% interval.](../../plots/p1-cal-completeness.png)

![First-pass flipped-record rates across score cutoffs. The frozen cutoff is highlighted.](../../plots/p1-cal-first-pass-noise.png)

## Technical details

| Measurement | All completed | At least eight observing quarters |
| --- | ---: | ---: |
| Search records | {all_['stars']} | {qualified['stars']} |
| Planted signals recovered | {ratio(recovered)} | {ratio(qualified['completeness'])} |
| Recovery among injections with at least one observed dip | {ratio(all_['observed_only'])} | {ratio(qualified['observed_only'])} |
| Recovery among injections ≥1,000 ppm with at least one observed dip | {ratio(big)} | {ratio(qualified['big_observed_injections'])} |
| Unmodified records flagged by DEC-14 | {ratio(pool)} | {ratio(qualified['pool'])} |

- The frozen benchmark scorer can match the planted signal by periodic, paired-dip or single-dip evidence. Of the recoveries, {modes['periodic']} were periodic orbit matches, {modes['paired_dips']} were paired dips and {modes['single_dip']} matched a single dip. Dip matches alone do not establish an orbit. No search settings were changed. Small bins have wide exact 95% intervals; counts and uncertainties are in the [statistics receipt](statistics.json).
- The [vetting pool](vetting-pool.json) identifies unmodified stars and qualifying peaks, with quarter counts and an eight-quarter flag. The pool rate ({ratio(pool)}, 95% interval {bounds(pool)}) measures workload, not false alarms. Its members can include real planets or astrophysical variability.
- On the independent [320 reflected records](../READY-01/consistency.md), the frozen threshold flagged {ratio(fixed)} on the first pass, exact two-sided 95% interval {bounds(fixed)}. This does not calibrate false alarms for the whole multi-pass pipeline. The overall calibration gate stays open.
- Completed {ratio(n)} of frozen enrollment. Below eight quarters: {len(short)} records, including {sum(row['planted'] for row in short)} with planted signals. Run criteria: {verdict}.
- [Manifest and injection truth audit](verification.json), [seal](sealed.json), [compressed search receipts](receipts.jsonl.gz), and [run plan](../../runs/P1-CAL.md). Bundle SHA-256: {audit['bundle_sha256']}.
""")
    pool_records=audit["unmodified_vetting_pool"]
    write(out/"vetting-pool.json",dict(bundle_sha256=audit["bundle_sha256"],unmodified_stars=pool["total"],
           selected_stars=pool["count"],rule="DEC-14",records=[
               dict(r,meets_eight_quarters=r["quarters"]>=8) for r in pool_records]))
    stamp=datetime.now(timezone.utc); at=stamp.strftime("%Y-%m-%dT%H:%M:%SZ")
    status_p=root/"docs/status.json"; st=load(status_p)
    st.update(observed_at=at,valid_until=(stamp+timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ"))
    st["now"]={"title":title,"detail":detail+" We still need to test how often the full search is fooled by noise.","started":at[:10]}
    st["gate"]["curves_calibrated"]=False
    st["calibration_work"]=dict(completed_records=n["count"], target_records=n["total"],
        planted_signals_found=recovered["count"],planted_signals_completed=recovered["total"],
        unmodified_records_flagged=pool["count"],unmodified_records_checked=pool["total"],
        below_eight_distinct_quarters=len(short))
    for w in st.get("workstreams",[]):
        if w["title"]=="500-star calibration run":
            w.update(title="Calibration searches finished",detail="The practice-planet results are public. The full-search false-alarm check is still open.",state="complete")
    st["results"].insert(0,dict(title=title,detail=detail,href=f"https://github.com/junovhs/coldworlds/blob/main/{rel}",at=at))
    st["plots"][0:0]=[
        dict(title=title,src="plots/p1-cal-completeness.png",caption="Recovery by dip depth and orbit length. Blue is all completed trials; gold uses the eight-quarter minimum."),
        dict(title="How often noise fooled the first search pass",src="plots/p1-cal-first-pass-noise.png",caption="First-pass noise check on 320 independent records; not a false-alarm estimate for the full search.")
    ]
    write(status_p,st)
    man=root/"shards/manifest.json"; m=load(man)
    cal=next(r for r in m["shards"] if r["id"]=="P1-CAL")
    for k in ("verified_unsealed_receipts","checkpoint","checkpoint_sha256"): cal.pop(k,None)
    cal.update(status="verified",receipt_sha256=audit["bundle_sha256"],run_checks=checks,
               report=rel,false_alarm_calibrated=False,calibration_stars_verified=n["count"])
    write(man,m)
    ledger=root/"RESEARCH_LEDGER.md"; first,rest=ledger.read_text().split("\n\n",1)
    ledger.write_text(f"{first}\n\n## {at} — {title}\n- Verified {n['count']} sealed records: {ratio(recovered)} planted signals recovered, {ratio(pool)} unmodified records flagged for triage. Full-search false alarms remain uncalibrated. [Charts and receipts]({rel}).\n\n{rest}")
    print(title); print(detail); print(verdict)


if __name__=="__main__":
    publish(Path(sys.argv[1]).resolve())
