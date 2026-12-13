# 500-host selection method: v0 (PROPOSED, not executed)

Status: **proposed for independent science review** (CW-CR-001 Q4.5 step 1). Not yet approved by the Captain. **No selection has been run on the real roster.** Execution happens once, after the review, a versioned revision that resolves any material objections, and the Captain's approval (steps 2–5). Then the roster and block order are frozen (step 6).

Governing text: CW-EO-001 §4.1–4.2, CW-CR-001 Q4, launch conditions L5–L8. Code: [`src/host_selection.py`](../../src/host_selection.py), tests [`tests/test_host_selection.py`](../../tests/test_host_selection.py) (synthetic rosters only).

## 1. Parent roster and eligibility
- Parent: the 3,521 entries of `shards/P1-HOSTS-targets.json` (sha256 `2884db87…`). This file already removed hosts with fewer than 8 long-cadence quarters (by archive product presence), the 8 benchmark controls and Hansen & Dittmann's 4 explicit exclusions.
- Exclusions: named lists, each one a reason. Every rejected KIC keeps all of its reasons in the output. Lists known today: the R1 known-planet development list (`docs/reports/CAL-V/known-targets.txt`) and the false-positive development list (`docs/reports/CAL-V/fp-targets.txt`), which leave a provisional 3,278 eligible (GATE-21). The final lists come from the GATE-20 exposure audit (L6) and the roster verification (L5: identity, usable cadences, crowding, catalogue status). They are frozen before execution.
- Prior-search overlap (Hansen & Dittmann 2026, exact roster unavailable) is **labelled, not excluded**. A previously searched star can support a new result (§4.1).
- Known timing-variable (TTV) systems have no special path in or out. The code has no override parameter.

## 2. The random comparison arm (drawn first)
- 100 stars are drawn from the frozen eligible pool **before any score is computed**: the eligible KICs sorted by SHA-256 of `"<seed>|random|<kic>"`, first 100.
- The arm depends only on the eligible pool and the seed. A later revision of the weights cannot change it (tested).

## 3. The ranked arm (400)
Components use pre-existing catalogue metadata only. They never use unexplained dips, search outputs or event archives (§4.2).

| Component | Better | Weight | Source (fixed before execution) |
|---|---|---:|---|
| `multiplicity`: confirmed + candidate KOIs on the star | higher | 0.25 | frozen KOI table `docs/reports/P1-HOSTS-readiness/koi.csv.gz` (sha256 `3a8811a8…`) |
| `cdpp_long_ppm`: Kepler noise on long-transit timescales (12 h rms CDPP) | lower | 0.25 | Kepler DR25 stellar table, `rrmscdpp12p0`, fetched once and hashed |
| `useful_quarters`: long-cadence quarters with usable data | higher | 0.25 | the roster inventory today (product presence); replaced by the cadence preflight's usable count when L5 delivers it |
| `tess_sensitivity`: predicted useful TESS sensitivity | higher | 0.25 | expected SNR of a fixed reference transit (1,000 ppm, 12 h), summed in quadrature over the SPOC/FFI sectors that observe the star, with per-sector noise from its TESS magnitude. **Not** a raw sector count (Q4.3). |

- **Score:** the weighted mean of the star's mid-rank percentiles, computed within the ranking pool (eligible minus the random arm). Percentiles are bounded, so no single extreme value can carry a star.
- **Missing values:** the missing component gets the neutral percentile 0.5. It is flagged on that star, and counted per component in the output.
- **Ties:** scores are rounded to 12 decimals. Ties are broken by SHA-256 of `"<seed>|tie|<kic>"`, ascending (not by KIC order, which tracks sky position).
- **Concentration diagnostic** (output, not a rule): for each component, the share of the 400 that would also be in that component's own top 400. A value near 1 means one feature alone almost decides the sample.
- **Descriptive audit** (output, never a quota, Q4.2): distributions of the eligible pool, the ranked arm and the random arm by magnitude, stellar radius, noise, multiplicity, long-period window sensitivity, detector history (module/output, years on failed modules), prior-search exposure and follow-up opportunity.

## 4. Blocks
Both arms are put in seeded order (SHA-256 with purposes `ranked-order` and `random-order`). They are then dealt into the Captain's blocks: 40+10, then four blocks of 80+20, then 40+10. The order inside each block is seeded too (`block-<n>`).

## 5. Shortfall
If fewer than 500 stars are eligible, all of them are used. The random arm is ⌊N/5⌋ and the ranked arm takes the rest. The block skeleton is filled in order until each arm runs out, and the shortfall is reported (§4.2).

## 6. Seed
`seed = "CW-HOSTS500-v0-2026-12-13"`, committed here before any execution. Git history shows this file predates any selection output.

## 7. Reproduction check
`python -m src.host_selection <inputs.json> --seed CW-HOSTS500-v0-2026-12-13 --out <out.json>` writes canonical JSON that includes the inputs' SHA-256. Re-running it must give byte-identical output (tested on synthetic rosters).

## 8. Known limits (stated now, not after)
- One hundred random stars cannot establish a difference in rare discovery rates (Q4.4). The arm describes what the targeting may overlook.
- Ranking toward quiet, well-covered multi-planet systems may pick the most-searched systems (Q4.1). This is the reviewer's main question. v0 limits it with equal bounded weights, and it labels (does not score) prior-search exposure.
- The campaign's yield can't be extrapolated to all Kepler stars (§4 preamble).
