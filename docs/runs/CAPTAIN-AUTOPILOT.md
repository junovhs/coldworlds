# Captain autopilot: from now to "ready to grind" (owner's order, 2026-12-11)

The owner handed Phase 1 to the captain (Claude) and stood the Dot down except for sealing CAL-04. The owner doesn't want questions. The next thing they hear must be either **"We're ready to grind, we've done the tests, we can now grind with confidence. Say the word and we can begin."** or, only if the evidence says so, a plain statement of why that is impossible and what the alternative plan is. Never claim readiness without receipts for every checklist item.

The gate is DEC-17: checklist R1–R10 in [`SCIENCE-ANSWERS-2026-12-11.md`](SCIENCE-ANSWERS-2026-12-11.md). The umbrella issue is GATE-01.

## Each heartbeat session
1. `cd /home/juno/coldworlds && git pull --rebase`. Read `ishoo_status` (the handover), this file, and the "Progress log" at the bottom.
2. **Check running work:** `docs/reports/CAL-V/run/` (smoke-passed.txt, DONE, HALT.json; job counts per kind; `pgrep -f calib_campaign`; logs with Traceback or Segmentation). Also check `docs/reports/P1-CAL-NULL/scramble500-service/` until it is sealed. On a single crashed job: recover per DEC-16 (re-run that job alone into `docs/reports/CAL-V/recovery/`, never the original folder). **Transient network errors** (`SSLError`, `ConnectionError`, `ReadTimeout`, HTTP 5xx in a job log) are not science failures: at the end, move HALT.json to `incident-<time>.json` and relaunch `scripts/run_calv.sh`, which re-runs only jobs without receipts; repeat as needed and note it in the CAL-V incident log. On HALT for any other reason, or a repeated non-network error: diagnose, fix, write the incident in `docs/runs/CAL-V.md`, then relaunch. The launcher skips jobs that already have receipts; move the old HALT.json to an incident file first.
3. **Do the next unblocked step** in the sequence below. Do the work, don't just plan it. Land each piece with `ishoo_claim` (worktree:false for anything touching run folders) and `ishoo_land`, naming the tests. Run `PYTHONPATH=. .ishoo/venv-pipe01/bin/python -m pytest -q` before each landing, and check `gh run list -L 3` is green after pushing.
4. **Compute rule:** at most 16 search workers in total, long runs detached with `setsid nohup`, output only in the main checkout (never in `.ishoo/worktrees/`). The captain signs off tier C runs. Tier D (the grind itself) is the owner's "say the word"; never start it.
5. Append one line to the progress log below (UTC time, what changed, what's next), update the `now` box in `docs/status.json` in plain English, and leave an `ishoo_note handover`.

## Sequence
1. **CAL-14: seal CAL-V and publish search-stage numbers** (R1 known planets, R2 completeness vs SNR, R3 null pass rates, R5 false-positive pass rate, R7 timing). Until CAL-V is done, work on step 2's code.
2. **VET-06: vetting v1.** Build it with tests while CAL-V runs; tune only once CAL-V is sealed. Split stars 50/50 with a fixed seed; set at most 5 thresholds on the tuning half; freeze them in a numbered DEC; evaluate the held-out half once. Science's ranking and rules are in the answers file (Q1).
3. **GATE-02:** R6 reproducibility rerun (500 stars, pinned environment, different worker count), R8 novelty matcher, R9 2027 ephemerides.
4. **GATE-03:** R4 purity forecast, R10 stop rules S1–S7 automated and shown to fire, and the tier-D grind plan (65,267-star Kepler FGK set in 10,000-star chunks; first chunk = TTV and multi-planet hosts, HOSTS-02).
5. **GATE-01:** when every item has a receipt, update AGENTS.md §3, set `gate.curves_calibrated` true only if the receipts back it, write the readiness summary at `docs/reports/READY-TO-GRIND/index.md`, and set the handover's next line to the readiness sentence above. Then stop: later heartbeats only check that nothing has regressed.

## If the evidence says no
Science's rules decide, not hope. If after-vetting null survivors in 300–700 d stay above 3e-3 per star, or vetting kills more than 50% of recovered injections there, apply Science's band rule: a separate low-reliability list (3e-3 to 2e-2) or no candidates from the band (above 2e-2). Re-run the checklist for the reduced scope. "Ready to grind" can be true for a narrower grind; say exactly what it covers.

## Progress log (newest last)
- 2026-12-11 04:40 UTC: DEC-17 adopted; CAL-V staged and launched (starts after scramble500, ETA about 22 h); receipts carry detector and gap context (CAL-13). Next: vetting v1 code (VET-06) while CAL-V runs.
- 2026-12-11 05:40 UTC: CAL-V smoke passed (8/8; receipts carry detector context) and the full queue started 05:34 UTC, ETA about 22 h. Built and landed: vetting v1 receipt features, same-channel coincidence check, scrambled-time mapping, tuning table, context backfill, search-stage scorer (VET-07 to VET-10, CAL-15). scramble500: 499/500, KIC 9141881 failed on a transient SSL download error; recovered and sealed 500/500 by the 05:15 heartbeat (OPS-18; 28/500 pass at search stage). Context backfill of earlier nulls is running (heartbeat). Next: detrending-robustness check; then tune once CAL-V is sealed.
