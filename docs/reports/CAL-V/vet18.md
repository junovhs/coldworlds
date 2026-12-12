# VET-18: vetting stage 4b, difference-image offset (tune side only)

Code: [`src/vetting_dio.py`](../../../src/vetting_dio.py), tests `tests/test_vetting_dio.py`. Receipt: [`vet18-tune-dio.json`](vet18-tune-dio.json) (every peak, every quarter's fit, sky offsets). Measured 2026-12-12 about 02:30–03:00 UTC on **tune-side** `plain` peaks from the CAL-V receipts then on disk: 21 false-positive KOI peaks (15 distinct KOIs) and 92 confirmed-planet peaks. 0 errors; 1 FP peak (K07886.01) had no quarter with enough local data.

## What it measures
The Kepler Data Validation approach (Bryson et al. 2013): per transit, the out-of-transit minus in-transit pixel image (side windows averaged so a linear drift cancels) shows only the source that dimmed. Per quarter, lightkurve's calibrated Kepler PRF plus a constant is fitted to the difference image and to the out-of-transit image; position errors come from 20 Monte Carlo refits with the per-pixel noise. Each quarter's offset (difference minus out-of-transit) goes to the sky through that quarter's WCS. A real background source keeps one sky position while Kepler rolls; pixel-frame systematics don't. So quarters are combined on the sky with a median and an error from their scatter (robust, parameter-free), and `dio_sigma` needs at least 3 quarters.

Two design results from the quick look, before the tune run:
- Combining **per season in the pixel frame** (as VET-17 did) gave confirmed planets 30σ: formal Monte Carlo errors miss PRF-model systematics. In the **sky frame** those systematics scatter between quarters and the robust error absorbs them.
- The target's **catalogue position** as the reference (DV's second offset) carried a constant ~2.7" offset in every star (a pixel-convention mismatch), so only the out-of-transit reference is used.

## Result (tune side)

| `dio_sigma` at least | 3 | 4 | 5 | 10 |
|---|---|---|---|---|
| False-positive peaks (of 20 measured) | 13 | 11 | 10 | 8 |
| Confirmed-planet peaks (of 92) | **4 (4.3%)** | 1 (1.1%) | 1 | 0 |

**The VET-18 check passes:** the two false positives the KOI table flags for a centroid offset sit far out, **K03900.01 at 37σ (10.4" offset, 3 quarters)** and **K04008.01 at 13.5σ (2.6", 16 quarters)**, while 4/92 confirmed-planet peaks (4.3%) reach 3σ (K01113.02, K00089.02, K00427.02 at 6.7σ, K00294.01). VET-17's flux-weighted shift had them at 4.9σ and 3.3σ, inside the confirmed spread.

Disclosed:
- Deep on-target binaries (K05317.01, K03589.01, K07329.01) also score high with tiny offsets (0.03–0.14"): at very high SNR the PRF mismatch becomes significant. They are caught by the size veto or would be by the secondary/V-shape stages anyway; the stage's job is the planet-sized blends.
- An unmodelled bright neighbour pulls the out-of-transit fit, so a crowded on-target transit can show a small fixed sky offset (a unit test documents it). Its cost is the confirmed-planet loss above.
- Null curves and injections carry no pixel signal, so this stage can't reduce the null false-alarm rate (R3/R4); it serves R5 (known false positives) and the grind's real candidates.

`dio` is in the rule engine as a switchable metric with grid [off, 3, 4, 5], one of the 5 tuned thresholds (DEC-21: data-chosen). VET-06 decides whether to switch it on, on the tune side only.
