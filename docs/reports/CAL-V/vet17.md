# VET-17: vetting stage 4, flux-weighted centroid shift (tune side only)

Code: [`src/vetting_centroid_offset.py`](../../../src/vetting_centroid_offset.py), tests `tests/test_vetting_centroid_offset.py`. Receipt: [`vet17-tune-centroid.json`](vet17-tune-centroid.json) (every peak, every transit, per-season shifts). Measured 2026-12-12 ~00:50–01:20 UTC on **tune-side** `plain` peaks from 2,818 CAL-V receipts: 19 false-positive KOI peaks (14 distinct KOIs) and 81 confirmed-planet peaks. 0 errors.

## What it measures
For each transit with data: lightkurve's flux-weighted (moments) centroid on the pipeline aperture from the streamed target pixel file (quality = 0), a straight line fitted to the out-of-transit centroid within ±3 durations, and the mean in-transit residual with its error. Transits are combined per Kepler season (the spacecraft rolls each quarter), with errors inflated when transits disagree. `centroid_sigma` is the Gaussian equivalent of the summed chi-square. It also reports the implied source offset in arcsec. Injections and nulls aren't measured: their signal is not in the pixels.

## Result

| `centroid_sigma` at least | 3 | 5 | 10 | 17 | 20 |
|---|---|---|---|---|---|
| False-positive peaks (of 18 measured) | 17 | 12 | 9 | 5 | 5 |
| Confirmed-planet peaks (of 81) | 27 | 14 | 5 | **0** | 0 |

The largest confirmed-planet value is 16.3σ (K03791.02). At a cut of 17–20σ the stage loses no confirmed planet and vetoes 5 false-positive KOIs: K03333.01, K03626.01, K06566.01, K00259.01, K07329.01.

## What it actually detects (checked against the KOI false-positive flags)
**All five are deep, on-target eclipsing binaries** (KOI flag `ss`, stellar eclipse; depths 2.4–46%). The two false positives the KOI table flags for a **centroid offset** (`co`), K03900.01 (359 d) and K04008.01, score only 4.9σ and 3.3σ, inside the confirmed planets' spread. A flux-weighted centroid moves in proportion to depth whenever the aperture holds any other light, so this significance is mostly a depth proxy. The implied source offset doesn't separate them either: confirmed planets reach 20" (K00564.02), noise-dominated for shallow transits.

So, as a veto:
- It adds nothing over stage 3 for deep binaries (the size veto already catches K00259, K03626 and K07329 on physical grounds).
- It doesn't catch the planet-sized background blends it was meant for (K03900, K04008, K01020 at 5.2σ) at any cut that keeps confirmed-planet loss under 5% (10σ already costs 5/81 = 6.2%).

`cent` is in the rule engine as a switchable metric (off by default, one of the 5 tuned thresholds if ever used). The VET-06 tuner may pick it only if it pays on the tune side; on this evidence it shouldn't.

## What this means for R5
Planet-sized blends need a **location** measurement, not a shift significance: a PRF fit to the difference image (out-of-transit minus in-transit) against the out-of-transit image, the Kepler DV approach. That is filed as VET-18. Its check: K03900.01 and K04008.01 offset at ≥ 3σ, with confirmed-planet loss ≤ 5%. TRICERATOPS (VET-06, final survivors) also weighs nearby sources. R5 is **not** met.
