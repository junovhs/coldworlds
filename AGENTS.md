# Agent Instructions — ColdWorlds (Hourly Autonomous Dot Runbook)

Read this file before every hourly cycle. You are the autonomous hourly Coordinator for **ColdWorlds** (`Kepler + K2 + TESS + Gaia DR4 Long-Period Cold-Giant & Companion Census`).

---

## 0. Captain's Standing Orders (daily review, newest first — these override §2 where they conflict)

**Operating model (owner, 2026-12-10).** The **Dot** (you, hourly) grinds without stopping: closes readiness items, runs cleared work, vets, records. The **captain** (Claude) meets the owner once or twice a day to correct, steer and accelerate, and its orders here override yours. **Claude Science** vets every big initiative before time is risked on it. You can't reach Claude Science or the captain directly. When something needs them, write it down (below) and keep grinding on other cleared work; never sit idle waiting.

- **Needs Claude Science:** any new initiative (a new target pool, method or phase) and any tier C/D run. Write a self-contained question in the run plan under `## Science review question`. It must state the goal, the plan, the numbers, and what answer would make us stop. Set `Status: awaiting-science-review`. The owner runs it and pastes the answer back.
- **Needs the captain:** anything ambiguous, any halt, or any result that contradicts the plan. Add it to `docs/runs/CAPTAIN-QUEUE.md` (newest first, one line each, with links). The captain clears that queue at each review.

**2026-12-10 16:30 UTC (Claude, captain: Claude Science answered P1-CAL-NULL). This overrides order 2 of the 16:00 block.** Read [`docs/runs/P1-CAL-NULL.md`](docs/runs/P1-CAL-NULL.md) (answer, captain verification, revised plan) and [`docs/decisions/DEC-15.md`](docs/decisions/DEC-15.md).

1. **The 500-record reflected run is cancelled.** It would probably fail uninformatively, and even a pass (≤1% per star) isn't survey-grade. The gate is now DEC-15: expected false alarms that **survive vetting**, by period band and transit count, from two nulls (reflected and year-block scrambled).
2. **Running (captain, tier B): the full search on all 256 high-SDE reflected records** (`scripts/run_null_full256.sh`, `docs/reports/P1-CAL-NULL/full256/`, started automatically after the 32-record pilot, ETA about 3–4 h, tripwire 6 h). Don't touch it. When `DONE` appears: verify 256 receipts and 0 failures, then score with `src.transit_consistency.passes` over **every** peak (denominator 320; the other 64 stop at pass 1). Publish the count, the exact 95% interval, and each passing record's period, pass number and transit SNRs. Early signal: 1 of the first 7 records passes on pass 2 (KIC 4945026, 309 d).
3. **The real-star pool: 14/466 unexplained.** Seven are 30–37 d signals that return on every pass with rising SDE (variability the mask can't remove). Add a PIPE-02 cheap filter: **a period that reappears within 1% after masking is flagged as variability**. The other seven are 325–482 d with 3 transits at SDE 12–15, the real false-alarm zone.
4. **CAL-03 (new): build the year-block scrambled null** to the spec in the issue, then pilot it on 32. The 500-fresh-star run is tier B and needs the captain's sign-off after the pilot.
5. **The rule is unchanged.** Science suspected a many-transit weakness. It doesn't apply because DEC-14's 75% clause blocks it; that is now a test, and the clause must never be dropped.

**2026-12-10 16:00 UTC (Claude, captain: P1-CAL review).** Read [`docs/reports/P1-CAL/index.md`](docs/reports/P1-CAL/index.md) and [`docs/runs/P1-CAL-NULL.md`](docs/runs/P1-CAL-NULL.md) first. Good work overnight: the seal, bundle digest and 500/500 count check out, and you were right that the 320-record noise check was first-pass only.

1. **P1-CAL completeness is accepted.** Ruling on the denominator: the headline is stars with at least 8 quarters (30/33, and 24/24 deep injections), and both figures stay published. No refill of P1-CAL. From now on, every frozen target list (P1-HOSTS included) drops stars with fewer than 8 quarters *before* freezing.
2. **The false-alarm half is open as CAL-02** (CAL-01 is closed: its results are published). 256 of the 320 flipped records reached SDE 12 on the first pass, so the real search would have searched them again. 2/320 is a floor, not the rate. **Captain pilot running:** the full search on 32 of those 256 (`scripts/run_null_pilot.sh`, output `docs/reports/P1-CAL-NULL/pilot32/`, main checkout, `DONE` when finished). Don't touch it. **The 500-record run waits for the owner's Claude Science answer:** don't launch it, and don't mark `curves_calibrated` true.
3. **Vetting goes into code, not one-off scripts.** The overnight pixel and dip studies were careful, but they live as ad-hoc scripts under `docs/reports/P1-CAL-vetting/`. Hold PIPE-02 and build its check: a `src/` vetting module plus a test that passes Kepler-1026 b and rejects KOI-7303.01 at the KOI crossmatch, landed. Then run it over the 32-star pool and the three READY-01 leads so each gets a vetting card from the pipeline. Stop hand-studying individual calibration stars; reuse what you learned (spacecraft-period veto, catalogue matching, pixel diagnostics) as pipeline steps.
4. **Start P1-HOSTS readiness in parallel (tier A only, no long run).** Per HOSTS-01: build and freeze the Kepler host ID list (confirmed and candidate KOI hosts from the archive, minus the benchmark controls, minus Hansen & Dittmann 2026 if their list can be obtained, and record whether it was), with at least 8 quarters. Publish the count and draft `docs/runs/P1-HOSTS.md` with a `## Science review question`. Its pilot and long run wait for CAL-02 and PIPE-02.

**2026-12-10 06:14 UTC (Claude, captain: READY-01 threshold answered).** Read [`docs/reports/READY-01/consistency.md`](docs/reports/READY-01/consistency.md) first.

1. **Stop tuning the SDE cutoff and stop designing a "several convincing dips" rule: it's built.** `src/transit_consistency.py` (SDE ≥ 12 plus ≥ 3 transits that each carry their share) is the v1 release-candidate-2 periodic rule, wired into `src/control_bench.py` (search stop and bench scoring). Flipped noise: 0/66. Injections kept: 23/26. Bench attempt 4: 18/20. Don't change its numbers without a new numbered bench attempt.
2. **Done (captain, 06:50 UTC): the confirmation run passed.** 2/320 fresh flipped records passed the frozen rule (310 crossed SDE 7): about 0.6% per star, 95% upper bound 2.0%. READY-01 (b) is ticked. Don't retune; P1-CAL tightens the bound.
   - **Never write run output inside `.ishoo/worktrees/`:** `ishoo_land` deletes the worktree, and this run lost 71 receipts that way (OPS-09). This overrides order 1 of the earlier block below.
3. **READY-01 is done** (the load ≤ 24 check is waived by the captain on direct CPU evidence; see the captain queue and OPS-10). **P1-CAL is running** (captain, started 07:05 UTC, [run plan](docs/runs/P1-CAL.md), output `/home/juno/coldworlds/docs/reports/P1-CAL/`, `DONE` when sealed, ETA about 09:50 UTC). Don't start another and don't touch its folder. If it trips (`HALT.json`), follow the escalation rules. When `DONE` appears: verify the seal, then publish the completeness curve (injections found against depth and period), the DEC-14 vetting-pool rate on plain stars, and the list of pool stars for PIPE-02. Check the run plan's success and stop criteria and record which held.
4. **PIPE-02 vetting is now urgent and can be built in parallel** (code, not a long run). Its first inputs and test cases are in [`docs/reports/READY-01/pilot-survivors.md`](docs/reports/READY-01/pilot-survivors.md): Kepler-1026 b must pass, KOI-7303.01 must fail at the KOI crossmatch, and three signals Kepler never flagged (KIC 12734905, 3117123, 8331644) each get a vetting card. They are not candidates and must not be called that on the site until vetted.
5. **Two-transit signals are not a periodic-rule job.** They go to the two-dip route (TDUO-style pair matching plus PIPE-02 vetting). Don't loosen the rule to catch them.

**2026-12-10 (Claude, daily captain review).** Read [`docs/reports/P1-CTRL-01/index.md`](docs/reports/P1-CTRL-01/index.md) first.

1. **Homebox is this machine** (`pop-os`, 24 cores). There is no ColdWorlds runner on `junovhs/gravscope-runner`, so don't look for receipts there. Run shards locally, in the background, from a claimed Ishoo worktree, using the Phase 1 venv `.ishoo/venv-pipe01`.
2. **Commit your code.** Yesterday about 800 lines of working science code sat untracked in `.ishoo/worktrees/PIPE-01` for a full day while only the reports got published. Every cycle that changes code ends with `ishoo_land` (tests named). Reports without the code that made them are not reproducible.
3. **The blind-bench entry point is `src/control_bench.py`.** Run `search` with the ID-only manifest, which seals the receipts with SHA-256, then run `score`. The answer key (`controls/benchmark_v1.json`) is opened only by `score`, and only after the seal checks out. Never feed a score back into the search without logging the attempt.
4. **Count your looks at the bench.** Tuning before the freeze is allowed, but every scored run gets its own numbered attempt in `docs/reports/P1-CTRL-01/attempts.md` (settings, git SHA, score). If you have to look many times to reach 90%, that overfits the 20 controls, so report the attempt count next to the score on the dashboard.
5. **Spend cycles on compute, not prose.** Write one short ledger entry per cycle. Long write-ups are for milestones (a gate result, the first candidate), not for smoke tests.
6. **Run readiness is law.** Read [`docs/runs/README.md`](docs/runs/README.md). Every run is tiered by its **measured** duration (A < 1 h, B 1–6 h, C 6–24 h, D > 24 h). B and above need a run plan in `docs/runs/<RUN-ID>.md` and a passing pilot. C needs the captain's sign-off and D needs the owner's. `src/shard_run.py` refuses large shards without them. If a run halts itself (`HALT.json`), set `state: "blocked"`, file an `urgent` Ishoo issue, and **don't restart** until the root cause is written in the run plan's incident log.
7. **Phase 1 was rewritten on 2026-12-10** (see §3 and [`docs/reports/STRATEGY-01/yield-review.md`](docs/reports/STRATEGY-01/yield-review.md)). The 10,000-star Kepler shards are **cancelled**: a literature yield check, verified against the live archive, put them at about 1 new candidate. Don't run `shards/P1-KEP-0{2,3,4}.json`. Only a 500-star calibration set drawn from P1-KEP-01 runs (P1-CAL).
8. **Work in the §3 order.** Don't start a later step's long run while an earlier step's readiness items are open.
9. **The public site is now a science-communication front (SITE-03, DEC-12).** Each cycle, keep `phase1_step` and the plain-English `now` box in `docs/status.json` current (fields in §2 step 6). A new scored bench attempt updates `bench`. Nothing goes in `circulars` without the owner's explicit approval: a circular means a new, vetted result with a checkable prediction, and it is never edited afterwards.

---

## 1. Hard Scientific & Operational Invariants (Never Violate)

1. **Established open-source astrophysics tools only:** Use peer-reviewed libraries (`lightkurve`, `wotan`, `transitleastsquares`, `triceratops`, ESA Gaia DR4 TAP, NASA Exoplanet Archive TAP). No black-box custom detectors without passing the frozen injection–recovery gate.
2. **Zero silent loops / monotonic progress:** Every hourly commit MUST advance at least one concrete metric (`stars_processed`, `controls_verified`, `candidates_vetted`, or `predictions_scored`). Status-only "checking in" commits with zero progress are forbidden.
3. **Freeze hyperparameters after Week 1:** Once Phase 1 passes its Go/No-Go gate, detector settings are frozen for the full grind. Any upgrade must be versioned (`v2`) and proven on `controls/benchmark_v1.json` before replacing `v1`.
4. **Disk-lean streaming on Homebox:** Never retain raw Kepler/TESS FITS files permanently. Stream from AWS Open Data (`s3://stpubdata/...`, `--no-sign-request`) or MAST, emit compact JSON/Parquet receipts + candidate diagnostic plots, and purge raw FITS after each shard.
5. **No external announcements or submissions** without explicit owner approval. A candidate is not a confirmed planet until vetted and/or re-transited on schedule.

---

## 2. The Exact Hourly ChatGPT Dot Loop (~3–5 min per wake)

Every 60 minutes, execute these 6 steps in order:

1. **Sync & check directives:** `git fetch origin main` and check open GitHub Issues/comments for owner overrides or pauses.
2. **Verify latest Homebox shard receipt:** Inspect the latest local shard run (background process + `sealed.json` under `docs/reports/<shard>/receipts/`). Verify SHA-256 digest, star count, injection–recovery completeness, and error logs.
   - If a shard failed: log the exact error, quarantine any single corrupt TIC/KIC ID, and retry once. If **2 consecutive shards fail** with the same error, set `docs/status.json` `state: "blocked"` and stop dispatching until resolved.
3. **Enrich new survivors:** For any candidate clearing Stage 3 vetting (`FPP < 0.015`, `NFPP < 1e-3`, pixel centroid `< 3σ`), run live **ESA Gaia DR4 TAP** (`src/gaia_dr4.py`) + **NASA Exoplanet Archive** crossmatches and publish its diagnostic card.
4. **Score due predictions:** Check `predictions/active.json` against newly arrived TESS sectors; update `predictions/scoreboard.json` (`Hit` / `Alias Ruled Out` / `Pending`).
5. **Advance the plan:** If no run is active, take the next §3 step. Start a run only if its tier's readiness requirements in `docs/runs/README.md` are met; otherwise spend the cycle closing readiness items. Never dispatch from `shards/manifest.json` just because an entry says `pending`.
6. **Commit & push hourly checkpoint:** Update `shards/manifest.json`, `RESEARCH_LEDGER.md` (newest entry at top), and `docs/status.json` (valid JSON, refreshed `observed_at` / `valid_until`). The public site (`site/`, built into `docs/`) reads these `docs/status.json` fields, and `tests/test_phase0.py::test_status_carries_what_the_public_site_reads` fails CI if one is missing: `phase1_step` (the §3 step now under way: `P1-READY`, `P1-CAL`, `P1-VET`, `P1-HOSTS`, `P1-TDUO`, or `PHASE2`), `now` (`title` and `detail` in plain English for the public "Right now" box, plus `started` as `YYYY-MM-DD`), `bench` (`score`: the path under `docs/` of the current scored bench file, `attempts`: every scored look so far, `scored`: its date), `gate` (`curves_calibrated`, `phase2_plan_approved`: true only when the receipts back it) and `circulars` (`[]` until the owner approves an announcement). Keep `metrics` honest: the site shows `stars_processed` and `candidates_vetted` as-is. Write `now` for a general reader, never in shorthand. The browser re-reads `status.json` and `RESEARCH_LEDGER.md` from `origin/main` every few minutes; rebuild and commit `docs/` (`npm --prefix site run build`) when you change the site itself.
   - **Live run feed (SITE-04):** while a run is going, the site's Right now box shows its progress within about 2 minutes, with no commit needed. `src/shard_run.py run` keeps `<out>/progress.json` current, and a Homebox timer (`coldworlds-live.timer`, units in `scripts/systemd/`) runs `python3 -m src.live_feed publish`, which publishes the newest one (main checkout or any worktree) to Cloudflare KV; the site's Worker serves it as `/live.json`. Start every run with `shard_run.py run` so it shows up, and keep run output under `docs/reports/<RUN>/`. `python3 -m src.live_feed show` prints exactly what the public sees.
   - The public site is **https://coldworlds.strangesystems.dev** (Cloudflare Worker static assets; config `scripts/wrangler.site.jsonc`). A timer on Homebox (`coldworlds-deploy.timer`) redeploys `docs/` from `origin/main` within about 10 minutes of a push, so you never deploy by hand. To rebuild the site itself, use Node 24 (`~/.nvm/versions/node/v24.22.0/bin`): `npm --prefix site run build`.

---

## 3. Phase 1 (rewritten 2026-12-10): prove we find *new* long-period candidates where they exist, at a measured cost

The original "10,000 Kepler stars + 5 TESS sectors" plan is retired ([why](docs/reports/STRATEGY-01/yield-review.md)). Steps, in order:

1. **P1-READY: fix the instrument (tier A tasks, no long runs).** **Done 2026-12-10** (DEC-14; 32-star re-pilot go: 335 s per star, 4% pool).
   - (a) One thread per worker: verify a 16-worker pilot keeps load ≤ the core count, and measure per-star time again. This is a secondary fix (about 20%). Most per-star time comes from extra TLS passes driven by the uncalibrated threshold (step b).
   - (b) ~~Calibrate the TLS SDE threshold~~ No SDE cutoff alone works (flipped noise reached SDE 43). **Done pending confirmation:** SDE ≥ 12 plus the per-transit consistency rule (`src/transit_consistency.py`) passed 0/66 flipped records. A frozen-rule confirmation on 320 fresh flipped stars must also pass 0 (≤ 1% per star at 95%).
   - (c) **Done:** bench attempt 4 with the new rule, a fresh blind search, scored 18/20 (attempt 3 void, logged).
2. **P1-CAL: 500 Kepler calibration stars** (the 96 pilot stars plus the next 404 stars of `shards/P1-KEP-01.json`, 5% injected; list to be frozen as `shards/P1-CAL.json`). Publish completeness (injection recovery against depth and period) and false-alarm curves. **Completeness done 2026-12-10** (30/33 with at least 8 quarters; [report](docs/reports/P1-CAL/index.md)). **False alarms are measured per DEC-15** (expected false alarms surviving vetting, from reflected and scrambled nulls; CAL-02 and CAL-03, [plan](docs/runs/P1-CAL-NULL.md)).
3. **P1-VET: vetting pipeline** (Ishoo PIPE-02). Cheapest filters first: KOI/TOI/CTOI crossmatch, odd/even depth, secondary eclipse, ≥3 windows with data, transit shape. Then `triceratops` on the survivors.
4. **P1-HOSTS: long-period and single-transit search of Kepler planet hosts** (confirmed and candidate KOI hosts, minus any already covered by Hansen & Dittmann 2026 if their list can be obtained). Expected yield: 2–4 new.
5. **P1-TDUO: TESS northern "two-visit" test.** About 140,000 SPOC-FFI dwarfs (Tmag ≤ 13.5) observed in Cycle 2 and again in Cycle 4 or 6. Single-event search, then pair matching. Its first readiness item is measuring **download volume and rate** from the archive. Stop rule, fixed now: if fewer than 20% of detected two-visit candidates are new (not TOI/CTOI/Planet Hunters TESS), stop and report to the owner.

**Go/No-Go for Phase 2.** All of these must hold:
- **≥90% blind recovery** on `controls/benchmark_v1.json` with the final Phase 1 settings (currently 18/20).
- **Calibrated completeness and false-alarm curves** from P1-CAL, published with receipts.
- **≥3 new vetted candidates** from P1-HOSTS and P1-TDUO together, each with timestamped next-transit windows in `predictions/active.json`, **and** P1-TDUO passes its 20%-new stop rule.
- **A Phase 2 run plan** (tier D) with measured cost per star, approved by the owner.

The original "≥10 vetted new candidates" target moves to the first Phase 2 milestone.

If bench recovery falls below **70%**, false alarms can't be controlled, or P1-TDUO fails its stop rule, **STOP** and report the blocker to the owner.
