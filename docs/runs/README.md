# Run readiness: how ColdWorlds decides a long run is worth starting

> Governing order: [CW-EO-001](../orders/CW-EO-001.md) §10.1 (run discipline). Roles: Project Captain (ChatGPT) signs tier C; owner signs tier D and the first production launch; Execution Lead (Claude) runs.

**Principle (owner, 2026-12-10):** work from a plan, deterministically, and never waste a run. Failures will happen, but "we should have checked X first" must never be the reason a run was wasted. For long runs, up to **half the run's measured duration** may be spent on preparation.

A "run" is any batch computation: a shard, a calibration sweep, a re-search. Its tier comes from its **measured** wall time, the pilot's `projected_full_shard_hours` on this machine under real load. Never use an estimate. If no measurement exists yet, the run is tier B until a pilot measures it.

| Tier | Measured wall time | Required before start | Who may start it |
|---|---|---|---|
| A | < 1 h | Ledger line saying what and why | Dot |
| B | 1–6 h | Run plan (template below) + passing pilot (`src.pilot_check` → `go: true`) | Dot |
| C | 6–24 h | Tier B + every readiness item ticked with evidence + **independent science review** (Claude Science or owner-designated substitute) + **Project Captain** sign-off recorded in the plan (CW-EO-001 §10.1) | Execution Lead, after the Captain signs |
| D | > 24 h | Tier C + **owner approval** written in the plan | Dot, after the owner signs |

**Any new initiative** (new target pool, method or phase), whatever its length, also needs a Claude Science review of the plan before its first run. The Dot writes the question under `## Science review question` and sets `Status: awaiting-science-review`; the owner runs it and pastes the answer under `## Science review answer`. A good question gives the goal, the plan, the numbers, and asks what would make the plan a waste (see `docs/reports/STRATEGY-01/yield-review.md` for the first one).

Prep budget: tier C and D runs may spend up to 50% of their measured duration on preparation. Spending it is expected, not wasteful.

## Readiness checklist (tier B and above; every item needs evidence, not a tick)

Each item exists because skipping it cost, or nearly cost, a full run. The lesson is noted where one exists.

1. **Purpose and value.** Which decision does this run feed? What result would change the plan? What is the expected yield, with a cited source or a measured pilot rate? *(Lesson 2026-12-10: a 10,000-star Kepler run would have produced about 1 new candidate against a gate of 10. A literature yield check took 25 minutes; the run would have taken 4 days.)*
2. **Inputs frozen.** Target list SHA-256, code git SHA, settings constants, and the versions of every library.
3. **Outputs complete for every consumer downstream.** List each later step that reads these receipts (vetting, completeness curves, predictions, dashboard), and show that a pilot receipt contains what each one needs. *(Lesson: receipts lacked TLS odd/even and per-transit depths that vetting needs, so 10,000 stars would have needed a re-run.)*
4. **Thresholds calibrated on real data.** Every detection threshold has a measured false-alarm rate on this run's kind of data (scrambled or inverted real light curves), not a value borrowed from another mission. *(Lesson: SDE ≥ 7 came from 80-day K2 data. 13 of 14 real Kepler stars with no planet crossed it.)*
5. **Benchmark still passes** with the exact code and settings of this run (`control_bench` score unchanged, or a new attempt logged).
6. **Pilot at representative scale, on this machine, under the planned load.** It measures throughput, failures, receipt size and the candidate-pool rate. *(Lesson: a single-star timing of 5 minutes became 11 minutes in the 16-worker pilot. Receipts showed contention added only about 25% (287 s for a one-pass star versus about 230 s alone). The rest came from the uncalibrated threshold: 53 of 96 stars ran all 6 TLS passes at about 100 s each. Measure the cause before naming it.)* *(Lesson 2026-12-11: the captain launched a 22 h calibration campaign on an estimate borrowed from other runs, with only an 8-job smoke test. The owner caught it. Any run over 6 h now needs an automatic pause at a pilot stage, about 25% of a shuffled queue, with continue and stop criteria written in the plan before launch.)*
7. **Resources measured.** CPU threads per worker (no oversubscription), RAM, disk, and **network/download volume and rate**. The archive download can be the bottleneck rather than CPU.
8. **Failure handling tested.** Resume after kill, retry, and quarantine have each been exercised once.
9. **Tripwires set.** These are the conditions under which the run halts itself mid-way (see below).
10. **Success criteria and stop rule written before start.** What result counts as success, what counts as "stop and reconsider", and what happens next in each case.

## Tripwires (built into `src/shard_run.py`)

The runner checks these after every finished star. If one trips, it stops dispatching, writes `HALT.json` with the reason, and exits:
- failure rate above 5% after the first 50 stars
- elapsed time more than 1.5× the plan's `expected_hours`

## Escalation

1. **Runner trips** → `HALT.json`, and the run stops by itself.
2. **The Dot's next cycle** sets `docs/status.json` `state: "blocked"`, files an Ishoo issue labeled `urgent` quoting `HALT.json`, and **does not restart**. A restart needs a root cause and fix written into the run plan's incident log.
3. **The Execution Lead** diagnoses and fixes; a restart that changes the science, a protected boundary or substantial resources goes to the **Project Captain** first (CW-EO-001 §2.3).
4. **Tier D, or any run where the fix changes settings, targets or purpose,** goes back to the owner with a one-paragraph summary: what happened, what it cost, what changes, and the new ETA.

## Run plan template (`docs/runs/<RUN-ID>.md`)

```
# <RUN-ID>: <one line>
Tier: <A|B|C|D>    Status: draft | awaiting-science-review | approved | running | done | halted
expected_hours: <measured, from pilot-check.json>
Approved by: <Captain/owner + date>     (C needs the Project Captain + science review, D needs the owner in writing; CW-EO-001 §10.1)

## Purpose and value (1)
## Inputs (2)        targets sha256 · code sha · settings · versions
## Outputs and consumers (3)
## Thresholds and calibration (4)
## Benchmark (5)
## Pilot result (6)  link to pilot-check.json
## Resources (7)
## Failure handling (8)
## Tripwires (9)
## Success criteria / stop rule (10)
## Science review question
## Science review answer
## Incident log
```

`src/shard_run.py run` refuses any shard over 200 stars unless `docs/runs/<shard>.md` exists with `Status: approved` (or `running`) and an `expected_hours:` value, and the out directory holds a `pilot-check.json` with `go: true`.
