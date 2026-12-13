# Run plan: HOSTS-META (per-host observing metadata for the 500-host selection)

Status: **RUNNING** since 2026-12-13 07:13 UTC (pilot passed 07:12 UTC; ETA about 09:30 UTC). Tier B on the measured pilot rate (see §6). The Execution Lead launches tier B with a passing pilot (docs/runs/README.md). This is selection *preparation*, authorized by the Captain's Ruling [CW-CR-002](../orders/CW-CR-002.md) order 1. It is not a search, and no science review is needed beyond the approved method ([DEC-33](../decisions/DEC-33.md)).

## 1. Purpose and value
It feeds the frozen v1 selection's `kepler_window3` (35% weight) and `tess_followup` (15%, conditional on the Kepler window). It also feeds L5 roster verification (crowding, usable cadences) and the audit's detector-history table. Without it, the selection can't execute. The success criterion is complete coverage of the roster, not a yield. If more than 2% of hosts can't be read, report it to the Captain before any selection.

## 2. Inputs frozen
- Queue: all 3,521 `host_ids` of `shards/P1-HOSTS-targets.json` (sha256 `2884db87…`), in file order. Exclusions are applied later, at selection; metadata is collected for the whole parent roster so every rejection stays explainable.
- Code: `src/host_metadata.py` at the git SHA recorded in `run/git-sha.txt`. Products and cadences are exactly the search's (`src.kepler_stream` keys, Lightkurve's default quality mask, NaNs removed).

## 3. Outputs and consumers
One JSON per KIC in `docs/reports/HOSTS-META/run/` (main checkout; git-ignored while live, sealed digests committed): usable-cadence segments, product SHA-256s and sizes, and per-quarter MODULE/OUTPUT/CROWDSAP/FLFRCSAP. Consumers:
- `src.host_selection.kepler_window(segments_to_times(...))`, for the window score and its bands;
- `tess_followup` (it recomputes K from the same segments);
- L5 (crowding, usable quarters);
- the audit (detector history).

The pilot receipt (KIC 757450: 64,795 cadences in 784 segments, 18 products with hashes and headers, 26 KB) holds all of these.

## 4. Thresholds
None. No detection happens.

## 5. Benchmark
Not applicable: search code is untouched.

## 6. Pilot and resources
- Measured 2026-12-13 07:08 UTC: 4 hosts at 4 parallel workers took 17–19 s each (17–18 quarters), network-bound.
- The 32-host pilot at 8 workers (`LIMIT=32 scripts/run_hostmeta.sh`) runs under CALV-W15 hold's 16 search workers. It measures the rate under real load before the full launch. ETA = 3,521 × measured s per host ÷ 8.
- These are not search workers. Each holds one thread and does mostly network reads; RAM is under 300 MB each. The FITS files are read in memory and never written to disk.
- Network: about 0.3–1.3 MB per product, so about 15 MB per host and about 50 GB in total.

## 7. Failure handling
- Two passes: the second retries any host without a valid receipt, which handles transient network errors.
- A rerun skips valid receipts, so resume after a kill is safe.
- Receipts are written to a temp file and renamed, so a killed job leaves no half-written receipt.

## 8. Tripwires
`timeout 900` per host. The seal lists every host without a valid receipt (`HALT.json`), and the run never claims completeness it doesn't have.

## 9. Success and stop
- **Success:** DONE with 3,521/3,521, or HALT listing ≤ 2% failures. Those hosts are then re-run alone once (DEC-16 style, into `run-recovery/`). Any that still fail are recorded as "unreadable" eligibility rejections in L5, never imputed.
- **Stop and reconsider:** more than 2% unreadable, or a systematic failure (same error on many hosts).

## Pilot result (2026-12-13 07:12 UTC)
32/32 valid receipts in 74 s at 8 workers, under CALV-W15 hold's 16 search workers (load about 24): 2.3 s per host of pool time, 25.5 KB per receipt. The seal tested on a copy gave DONE with 32/32. Real window scores: a full 18-quarter host scores 0.94 at 300-450 d, 0.62 at 450-600 d and 0.16 at 600-730 d; a 14-quarter host scores 0.003 at 600-730 d. **Go.** Full ETA = 3,521 × 74/32 ≈ 8,140 s ≈ 2.3 h.

## Launch
2026-12-13 07:13 UTC: `setsid nohup scripts/run_hostmeta.sh > docs/reports/HOSTS-META/run.log`, from the main checkout, 8 workers, reusing the 32 pilot receipts. The output folder is git-ignored while live via `.git/info/exclude`. Seal and window scores: HOSTS-16.

## Result (2026-12-13, HOSTS-16)
Finished 09:26:43 UTC (started 07:12:42 UTC, 2.2 h against the 2.3 h ETA). **DONE: 3,521/3,521 valid receipts, 0 bad, no recovery needed.** Independently re-checked by `src.host_windows` (queue equals the frozen roster, queue digest and all 3,521 receipt SHA-256s match the seal, every receipt valid). The seal is committed as `docs/reports/HOSTS-META/seal.json` (byte copy of `run/DONE`); the receipts themselves (about 90 MB) stay in the git-ignored `run/` folder on Homebox and can be rebuilt from the archive, whose product SHA-256s they record.

Window table `docs/reports/HOSTS-META/windows.json` (`python -m src.host_windows docs/reports/HOSTS-META/run shards/P1-HOSTS-targets.json docs/reports/HOSTS-META/windows.json`, 67 s, single process): one row per roster host (3,521, none missing) with its receipt digest, quarters, cadences, `kepler_window3` and the three band values from the frozen v1 function; rows digest `4caf4c86…6e46`. Distribution: `kepler_window3` median 0.651 (10th percentile 0.404, minimum 0.019); 300-450 d median 0.934; 450-600 d median 0.601 (one host 0); 600-730 d median 0.150, 73 hosts at 0. Every host has at least 8 quarters (median 17). These are selection inputs only; the selection is not executed until the rest of the metadata and the L5 eligibility list are frozen (DEC-33).

## TIC match (2026-12-13, HOSTS-19)
`python -m src.host_tic shards/P1-HOSTS-targets.json docs/reports/HOSTS-META/tic-match.json` (MAST TIC v8.2 by its KIC column, 12 queries, 5.4 min, fetched 11:38 UTC; raw rows kept and hashed, `rows_sha256` 66714fa4…b946). **All 3,521 hosts have exactly one usable TIC row; none unmatched or ambiguous.** 58 are TIC "SPLIT" rows (a 2MASS source resolved into several Gaia stars): matched, but flagged because their photometry and contamination may describe a blend. Tmag median 14.10 (range 6.32–18.15). **TIC gives no contamination ratio for 2,742 of the 3,521 (78%)** (TIC v8 computes it mainly for Candidate Target List stars), so HOSTS-17's dilution step needs a written policy for those hosts before any SNR is computed: an unknown stays unknown, never zero.

## Incident log
(none)
