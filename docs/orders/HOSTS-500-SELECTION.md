# 500-host selection method: v1 (PROPOSED, not executed)

Status: **v1, APPROVED by the Captain on 2026-12-13 ([CW-CR-002](CW-CR-002.md), [DEC-33](../decisions/DEC-33.md)) at commit `42ed456`. The weights are frozen.** **No selection has been run on the real roster.** It runs once, after approval (step 5). Then the roster and block order are frozen (step 6).

History: v0 (2026-12-13 05:50 UTC, commit `387cfc6`) went to Claude Science. The review ([answer](../runs/SCIENCE-QUESTION-HOSTS-SELECTION.md#answer)) kept the 400 ranked + 100 random design and the random-first draw. It raised three material objections: the Kepler coverage measure, the TESS measure and the concentration diagnostic. v1 resolves each one (table in §9).

Governing text: CW-EO-001 §4.1–4.2, CW-CR-001 Q4, launch conditions L5–L8. Code: [`src/host_selection.py`](../../src/host_selection.py) (`SCHEMA = coldworlds.host-selection.v1`), tests [`tests/test_host_selection.py`](../../tests/test_host_selection.py) (synthetic rosters only).

## 1. Parent roster and eligibility
- Parent: the 3,521 entries of `shards/P1-HOSTS-targets.json` (sha256 `2884db87…`). This file already removed hosts with fewer than 8 long-cadence quarters, the 8 benchmark controls and Hansen & Dittmann's 4 explicit exclusions.
- Exclusions: named lists, each one a reason, and every rejected KIC keeps all of its reasons. Known today: the R1 known-planet development list and the false-positive development list, which leave a provisional 3,278 eligible (verified 2026-12-13 with `purity_forecast.eligible_hosts`). The final lists come from GATE-20 (L6) and roster verification (L5: identity, usable cadences, crowding, catalogue status). They are **frozen before the random draw**, independently of it.
- Prior-search exposure is labelled, not excluded or scored: `documented`, `probable`, `unlikely` or `unknown`. For Hansen & Dittmann 2026, `probable` is reconstructed from their published selection (the Holczer et al. timing catalogue; the six-day inner-planet cut, with both readings of it recorded where the abstract and methods disagree). A numerical exposure penalty needs evidence of different *remaining* recovery prospects first.
- TTV systems have no special path in or out. The code has no override parameter.

## 2. The random comparison arm (drawn first)
100 stars come from the frozen eligible pool before any score is computed: SHA-256 of `"<seed>|random|<kic>"`, first 100. The arm depends only on the eligible pool and the seed. v1's weight changes cannot affect it, because the seed is unchanged.

## 3. The ranked arm (400)
Components use pre-existing catalogue metadata, cadence timestamps and quality flags. They never use flux excursions, search outputs or event archives.

| Component | Better | Weight | Definition |
|---|---|---:|---|
| `multiplicity` | higher, **capped at 3** (1, 2, 3+) | **0.20** | confirmed + candidate KOIs on the star in the frozen KOI table (`koi.csv.gz`, sha256 `3a8811a8…`); unresolved identity is settled in L5, not imputed |
| `cdpp_long_ppm` | lower | **0.30** | Kepler DR25 12 h rms CDPP (`rrmscdpp12p0`), fetched once and hashed; a missing value is recovered from an authoritative source or gets a frozen documented fallback |
| `kepler_window3` | higher | **0.35** | probability of ≥ 3 adequately observed transits: 44 log-spaced periods over 300–730 d (log-uniform weight) × 240 uniform phases, from the star's valid long-cadence timestamps; a transit counts if ≥ 50% of the in-transit cadences of a 12 h reference transit are usable (`kepler_window`). Sub-band values for 300–450, 450–600 and 600–730 d are published. |
| `tess_followup` | higher | **0.15** | **conditional** probability that at least one later predicted transit falls in usable TESS data where the 1,000 ppm, 12 h reference event reaches per-event SNR ≥ 7, averaged over the (period, phase) pairs that pass the Kepler window (`tess_followup`). TESS sectors are put on the Kepler timebase, with duplicate SPOC/FFI products removed, and archived vs scheduled observations are recorded separately. |

- **Score:** the weighted mean of mid-rank percentiles within the ranking pool (eligible minus random).
- **Missing values:** genuinely unknown metadata gets the neutral percentile 0.5, flagged. **Verified absence is a value:** no usable TESS coverage scores 0.0, not 0.5. A star with no Kepler window gets `tess_followup` 0.0.
- **Ties:** scores are rounded to 12 decimals, then broken by SHA-256 of `"<seed>|tie|<kic>"`.
- **Searchable range, stated plainly:** a three-transit search in Kepler's ~1,470 d has essentially no sensitivity beyond 735 d. This campaign tests 300–730 d. Longer periods are the project's wider aim, not this campaign's.

## 4. The mandatory audit (diagnostic only, produced by every execution)
The audit never changes the weights or the roster after execution.
- **Concentration, per component:** the seeded component-only overlap, plus the expected, minimum and maximum overlap over all ways of filling the boundary tie. A discrete attribute can't hide behind arbitrary tie order. Levels on the maximum, set as engineering judgements: < 60% acceptable, 60–75% investigate, 75–85% material concern, > 85% strong objection. Reference: two independent 400-star selections from ~3,178 overlap ~12.6%.
- **Category enrichment:** for multiplicity (capped), exposure class and detector history, each category's share of the ranked arm against its share of the pool.
- **Leave-one-component-out:** the fraction of the 400 replaced when each component is removed and the rest renormalized. Above 40% is flagged.
- **Joint brightness check:** Spearman rank correlations between components, and the overlap with a ranking on CDPP + TESS alone.
- **Missingness** for the eligible pool, ranking pool, ranked arm and random arm, with combinations. Review triggers: > 5% in a principal component (multiplicity, CDPP, Kepler window), > 10% in the optional one (TESS), or a ranked-arm rate more than 2× the pool's and more than 2 points higher. Triggers prompt a look at the metadata process. They never eject a selected star.
- **Descriptive tables** for each group: quantiles of magnitude, radius, CDPP, window (overall and per band) and TESS follow-up; frequency tables of multiplicity, exposure class and detector history.

## 5. Blocks
Both arms are put in seeded order and dealt into 40+10, then four blocks of 80+20, then 40+10, with seeded order inside each block.

## 6. Comparison integrity
- Both arms get identical search, vetting, follow-up and stopping rules.
- Arm membership is hidden from individual evidence reviewers wherever practical (the blind packet, HOSTS-03).
- Every assigned star stays in the published accounting, including failed searches and unusable records. **No discretionary replacements.**
- The first-block review covers operational failures, data quality and scientific validity. It is not a chance to revise the selection based on which arm produced more interesting events.
- **What the random arm can claim:** it describes the frozen eligible host population under this protocol: completion and failure rates, data quality and windows, preliminary-detection frequency, vetting workload, rejected-signal types, follow-up availability, and what the ranking overlooks. **It cannot establish that targeting increases rare discovery yield.** With 3 discoverable systems among 3,278, the random 100 contain none 91.1% of the time, and 0/100 gives a one-sided 95% upper bound of 2.95%. Differences between arms compare targeting strategies. They are not causal occurrence effects of any ranking feature.

## 7. Shortfall
If fewer than 500 stars are eligible, all are used: the random arm is ⌊N/5⌋, the ranked arm takes the rest, the block skeleton fills in order, and the shortfall is reported.

## 8. Seed and reproduction
`seed = "CW-HOSTS500-v0-2026-12-13"` (committed with v0, unchanged). `python -m src.host_selection <inputs.json> --out <out.json>` writes canonical JSON including the inputs' SHA-256. A rerun must be byte-identical.

## 9. How v1 answers the review
| Review requirement | v1 |
|---|---|
| Cadence-derived three-transit window replaces quarter count | `kepler_window3`, weight 0.35, sub-bands published; test against the analytic W₃(P) |
| Replace or demote sector-summed TESS SNR | conditional follow-up probability, weight 0.15 |
| Concentration corrected for ties | seeded + expected/min/max boundary overlap, enrichment tables |
| Component-removal and correlation diagnostics | leave-one-out (40% flag), Spearman, CDPP+TESS joint overlap |
| Missing sensitivity vs zero sensitivity | `None` vs 0.0 kept distinct (tested) |
| Mandatory audit with categorical tables | the audit runs inside `select()`; there is no option to skip it |
| Multiplicity capped and reduced | cap 3, weight 0.20 |
| Exposure reconstruction improved | four classes; Hansen & Dittmann `probable` reconstructed from published criteria (HOSTS-08 metadata step) |
| Random draw and blocks preserved | unchanged, same seed |

## 10. Known limits
- The weights are a reasoned allocation, not an optimization. The campaign won't claim they maximize discoveries.
- The 30–730 d known-planet recovery figures support rewarding quiet photometry overall. They don't show the ranking's performance at 300–730 d specifically.
- The 50% coverage rule for an observed transit approximates the detector's per-transit criterion (`src/transit_consistency.py` judges each transit's share of the signal, which needs flux). It is frozen here as a metadata proxy.
- The campaign's yield can't be extrapolated to all Kepler stars.

## 11. Frozen TESS metadata assumptions (HOSTS-17, CW-CR-002 order 1)
- **Archived coverage:** MAST TESSCut archived sector index (`docs/reports/HOSTS-META/tess-sectors.json`, 3,521/3,521 hosts, sectors 14–83, median 10 sectors; one entry per sector so SPOC/FFI duplicates cannot arise). Orbit intervals on the Kepler timebase (`BKJD = BTJD + 2167`) come from the hashed TESS orbit-time table (`docs/reports/HOSTS-META/tess-orbit-times.csv`, `docs/reports/HOSTS-META/tess-intervals.json`). Scheduled future sectors and sectors absent from TESSCut's archive index (post-sector-86) are excluded from archived coverage rather than assumed.
- **Noise model (`src/host_tess_followup.py`):** Sullivan et al. (2015, ApJ 809, 77 §6.3) / Stassun et al. (2018, AJ 156, 102): $F_0 = 1.5 \times 10^8\ \text{e}^-/\text{s}$ at $T = 0$, $N_{\text{pix}} = 16$ ($T < 10$), $9$ ($10 \le T < 12.5$), $4$ ($T \ge 12.5$), sky background $B_{\text{sky}} = 30\ \text{e}^-/\text{s}/\text{pix}$, read noise $10\ \text{e}^-/\text{pix}$ per 2 s exposure ($1,800/\text{h}$), systematic floor $60\ \text{ppm}$ in 1 h. Reference event: $1,000\ \text{ppm}$, $12\ \text{h}$, $\text{SNR}_{12\text{h}}(T, c) = [1000 / (1 + c)] / [\sigma_{1\text{h}}(T) / \sqrt{12}]$, threshold $\text{SNR} \ge 7.0$.
- **Dilution policy (exact physical bound, zero imputation of $c = 0$):** Stars with TIC v8.2 `contratio` ($779/3,521$) use $\text{SNR}_{12\text{h}}(T, c)$. For the $2,742$ hosts where TIC v8.2 omits `contratio`, we compute the strict upper bound $\text{SNR}_{\max} = \text{SNR}_{12\text{h}}(T, 0)$: $2,671$ stars have $\text{SNR}_{\max} < 7.0$ and are mathematically guaranteed non-detectable for all $c \ge 0$ (`tess_followup = 0.0`); the remaining $71$ bright stars ($2.02\%$) with $\text{SNR}_{\max} \ge 7.0$ and missing `contratio` stay `None` (neutral 0.5 in selection). Output hashed in `docs/reports/HOSTS-META/tess-followup.json` (`rows_sha256 387ce677…`).
