# P1-CAL-SCRAMBLE500: measure false flags after shuffling whole Kepler years

Tier: B
Status: running (Homebox service started 2026-12-11 03:43:44 UTC)
expected_hours: 2.9514 (pilot's observed 680 s × 500/32 ÷ 3600; holds measured effective throughput fixed, not a promised completion time)
Approved by: captain, 2026-12-11 03:30 UTC (AGENTS.md §0)

## Purpose and decision
Provide DEC-15's second negative control. Report search-stage and post-vetting counts separately, by period, transit count, and number of usable year blocks. These stars are not a production survey or candidates; do not assert pipeline calibration until full vetting evidence exists.

## Inputs
Frozen [500 IDs](../../shards/P1-CAL-scramble500-targets.txt), SHA-256 `2c6104bce8e6cfb16af2f6f000190689417aaa12a938257e4344797220f8d9e1`. [Selection receipt](../../shards/P1-CAL-scramble500-metadata.json), SHA-256 `415ad5534bf502e18c0972dffc4c3e8186cad3f93e388f2fd26523a65bf578f3`. CAL-06 rank and frozen KOI/EB catalogs, prior searched sets and 32 scramble-pilot stars excluded. 500 of the first 512 listed by rank qualify. Archive product coverage: 496 stars across five blocks; four across four. Product presence does not guarantee usable flux; each worker requires eight distinct usable quarters. Pin HEAD and both inputs on launch. Wotan 2.1.1, TLS 2.3.0, Lightkurve 2.6.0 (same versions as pilot, recorded in each receipt). Frozen DEC-14 detector unchanged.

## Pilot and prerequisite
The [captain's pilot](../reports/P1-CAL-NULL/index.md#second-null-pilot-year-block-scramble-on-32-fresh-stars-cal-04) sealed 32/32, zero failed, 3 flags with the existing rule, median 166 s. Start marker and seal mtimes differ by 680 s, at 15 workers. The requested KIC 10139448 [original light-curve check](../reports/P1-CAL-scramble500-readiness/index.md) is completed. Its strongest apparent drops are associated with a drift or a data gap; an astrophysical event remains unproven.

## Execution and safeguards
Detached from main, no other search workers at start, 16 processes maximum and one numerical thread per process. Stream AWS Open Data; no raw FITS cache. Output `docs/reports/P1-CAL-NULL/scramble500` is created fresh. Write the actual code and list hashes before dispatch. Stop dispatching and terminate active workers if failures exceed 5% after 50 finished, or elapsed time exceeds 15,938 s. Seal with `src.null_completion` and preserve failed logs; do not score incomplete data. DEC-16 governs recovery of exactly one crashed target in an untouched sibling folder. Pilot report and tripwire use distinct metrics; no per-star median is presented as wall time.

## Success and stop rule
Need 500 independently hash-verified receipts before giving a calibrated comparison, including stage-by-stage evidence of null vetting. Withhold final rates and log HALT if either the seal or recovery rule fails. Report the lack of two-block data as a coverage limitation.

## Incident log
None before launch.


## Launch incident (03:43 UTC, OPS-15)
The detached 03:41:19 UTC launcher and its workers stopped before writing any receipt, failure log, or final marker. The kernel journal showed no matching OOM kill or segfault; the termination cause is unconfirmed. Preserved `docs/reports/P1-CAL-NULL/scramble500/` intact. This was an empty launch, not a crashed target recovery under DEC-16.

At 03:43:44 UTC the same search settings and both frozen inputs started under Homebox's `coldworlds-scramble500.service` with output `docs/reports/P1-CAL-NULL/scramble500-service/`. Verified no concurrent search, at most 16 workers, and the same target and metadata SHA-256 values. The code at launch was `4989db76a`; search and completion code unchanged from `af2fd6a`. To reproduce this special empty-launch path, use the existing script via `systemd-run --user` with `--service-retry-empty` only while no search is running. The script refuses if the original folder contains results or failure evidence, and never overwrites either folder. Do not launch another copy.
