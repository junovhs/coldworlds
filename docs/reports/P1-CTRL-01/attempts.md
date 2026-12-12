# P1-CTRL-01 scored attempts (every look at the answer key)

Each row is one time `python -m src.control_bench score` opened `controls/benchmark_v1.json`. Search receipts were sealed (SHA-256) before each score.
Gate: ≥ 18/20 (90%). Hard stop below 14/20 (70%).

| # | Date (UTC) | Code base | Settings changed | Score | Misses |
|---|---|---|---|---|---|
| 1 | 2026-12-10 01:05 | `1241c7d` + PIPE-01 working tree | TLS 3 passes (30–1,000 d, SDE ≥ 7), Nuance dips SNR ≥ 7.1 per 30-min segment, period ±1% + ≥2 phase-matched windows | **17/20 (85%)** | KOI-351 f, Kepler-1593 b, TOI-1338 b |
| 2 | 2026-12-10 01:31 | same + change above | TLS up to 6 passes, stop at first pass with SDE < 7 | **18/20 (90%)** | Kepler-1593 b, TOI-1338 b |
| 3 | 2026-12-10 05:56 | `8b4068f` (READY-01), attempt-2 receipts rescored, no new search | SDE ≥ 12 (stop and match) + per-transit consistency rule (`src/transit_consistency.py`) | **14/20, void** | 14 periodic matches rejected: see note |
| 4 | 2026-12-10 06:13 | `829777c` (READY-01), fresh blind search with current code | same as attempt 3, receipts now carry vetting fields | **18/20 (90%)** | Kepler-1593 b, TOI-1338 b |
| 5 | 2026-12-12 11:54 | `c9118d0` (PIPE-04), fresh blind search | PIPE-04 known-planet mask: every catalogued KOI except the scored control's own KOI removed at 2x duration (Kepler hosts only) | **17/20 (85%)** | Kepler-87 c, Kepler-1593 b, TOI-1338 b |
| 6 | 2026-12-12 15:09 | `7a1400d` (PIPE-06), fresh blind search | wotan biweight window 1.5 d instead of 3.0 d (`COLDWORLDS_WOTAN_WINDOW=1.5`, recorded in receipts); no mask | **18/20 (90%)** | Kepler-1593 b, TOI-1338 b |

## Attempt 1 diagnosis (written before attempt 2 ran)

- **KOI-351 f** (2.9 R⊕, 125 d). Data covered 7 of 11 transits. The three TLS passes went to KOI-351 h (331.6 d, SDE 61), KOI-351 g (210.6 d, not a control) and a 632 d alias. This is a pass-budget miss in a system with eight planets.
- **TOI-1338 b** (circumbinary, 95 d). All three passes locked onto the host eclipsing binary at 43.83 d (6% deep, three times the 14.6 d binary period). Circumbinary transits shift by days from orbit to orbit, so neither strict test applies. This is a known-hard case for any fixed-period search.
- **Kepler-1593 b** (3.2 R⊕, 174 d). Data covered 7 of 8 transits. No matching TLS peak (best was 553.5 d, SDE 11.8), and no dip above SNR 7.1 at a predicted time. This is a sensitivity miss.

Change for attempt 2 (generic, not tuned to a specific planet): allow up to 6 TLS passes, stopping at the first pass below SDE 7. Quiet survey stars get cheaper, and crowded systems get more passes. Nothing else changed.


Attempt 2 note: the first seal of attempt 2 (01:20 UTC) was missing two hosts for infrastructure reasons: an S3 SSL reset on TESS 232608943 and a native crash (exit −11) on KIC 6541920. A score run on that partial seal gave 15/20. That counts as a look, but it is not a separate attempt because nothing scientific changed. Those two hosts were rerun with identical settings. One automatic retry per host was added to the runner, and the receipts were resealed at 01:31 UTC (`sealed.json` SHA-256 `ccc1d4bd…51e`).

Breakdown of the 18: 14 recovered as a repeating orbit (TLS SDE ≥ 7, period within 1%, ≥2 phase-matched windows), 2 as two separate dips at predicted times (NGTS-39 b, TOI-2134 c), and 2 as one dip where the data held only one transit (TOI-201 c, TOI-4600 c).

**Settings are now locked for all Phase 1 shards** (v1 release candidate). Any change from here is a v2 and is proven on this bench as attempt 3+.


Attempt 2 re-check (ISS-02, captain 03:50 UTC): the fixed scorer on the same sealed attempt-2 receipts, no new search, still gives 18/20.

**Attempt 3 is void, but it was a look and is counted.** The consistency rule reads `vetting.snr_per_transit`, and the attempt-2 receipts predate OPS-02, which added vetting fields to receipts. Every periodic peak therefore looked like "no transits with data" and was rejected, including TOI-201 b at SDE 141. The 14 that remained were all recovered by the dip tests. Fix: `transit_consistency` now refuses a peak without vetting fields instead of failing it, and the bench is re-searched with current code as attempt 4 (receipts in `receipts-attempt-4/`). The rule was chosen on flipped pilot stars and pilot injections only (docs/reports/READY-01/consistency.md), not on this bench.

**Attempt 4 (v1 release candidate 2).** A fresh blind search of all 16 hosts with the current code (sealed 06:12 UTC, `sealed.json` SHA-256 `4d049541…`, 0 failures), scored once. 18/20, the same two misses as attempt 2. All 14 periodic recoveries pass the consistency rule (weakest SDE 14.8, TOI-4600 b). The dip tests are unchanged and recover the other 4. The higher threshold cut TLS passes per host from 4.9 to 3.1 and mean wall time from 465 s to 386 s, measured with 8 extra workers running on the machine. Four scored looks so far (attempt 3 void).

**Attempt 5 (PIPE-05, known-planet mask; 2026-12-12).** Fresh blind search of all 16 hosts at `c9118d0` with `--known-mask controls/novelty/catalog.json --keep-map attempt-5-keep-map.json`, sealed 11:54 UTC (`sealed.json` sha256 `23efe91d…caa7`, 0 failures), scored once. **Disclosed departure from the blind protocol:** the keep map was built before the search from the controls' periods in the answer key (`src.known_mask.bench_keep_map`) so the scored planet is not masked. TESS hosts have no KOI rows and searched as before.

17/20, one worse than attempt 4. **Lost: Kepler-87 c** (191.2 d, 17 h transits). Its host's two short-period candidates (K01574.03 at 5.83 d and .04 at 8.98 d) were masked, removing 10.7% of cadences. At those periods a 0.7 d transit overlaps a mask window about 30% of the time, and the search returned the 2x alias at 382.3 d (SDE 29.2, 3 transits, passes DEC-14) instead of 191.2 d. Gained nothing: KOI-351 f was already recovered in attempt 4. Five scored looks so far (attempt 3 void).

Consequence: the mask as built is **not adopted for v1** (PIPE-05's rule: adopt only at >= 18/20). Removing cadences around short-period siblings clips long-duration transits of long-period planets, which is exactly the multi-planet host case the grind starts with. The cost is measured on 290 known planets by R1-MASK before any redesign, and any redesign is a new numbered attempt.

**Attempt 6 (PIPE-06 / CAL-26, 1.5 d detrending window; 2026-12-12).** Fresh blind search of all 16 hosts at `7a1400d` with `COLDWORLDS_WOTAN_WINDOW=1.5`, 12 workers, sealed 15:08 UTC (`sealed.json` sha256 `23dae1ee…`, 0 failures), scored once. 18/20, the same score and the same two misses as attempt 4, so the shorter window costs nothing on the bench. **Why 1.5 d (chosen before this search):** every R1 miss reading far below its catalogue SNR sits on a red-noise star after the 3.0 d biweight (CAL-26); a no-search probe over five windows on the 290 R1 planets and, independently, on 1,072 CAL-V planted planets put 1.5 d as the shortest window with no loss for long transits (`docs/reports/CAL-V/detrend-probe.md`). Not adopted by this attempt alone: R1-W15 and nulls under the same window come first. Six scored looks so far (attempt 3 void).
