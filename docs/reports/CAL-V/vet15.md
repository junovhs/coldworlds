# VET-15: vetting stage 3, implied companion size (tune side only)

Code: [`src/vetting_size.py`](../../../src/vetting_size.py), tests `tests/test_vetting_size.py`. Receipt: [`vet15-tune-size.json`](vet15-tune-size.json). Stellar table: [`controls/stellar/dr25-stellar.csv.gz`](../../../controls/stellar/) (Kepler DR25, Mathur et al. 2017, 200,038 stars, frozen with a SHA-256 manifest). Only **tune-side** stars (the fixed hash split of `src.vetting_tune.side`) were measured, from 2,050 CAL-V receipts (2026-12-11 ~20:40 UTC).

## What it measures
From the search receipt alone, with no light curve: radius ratio k = sqrt(TLS depth), implied companion radius k × R*, and the same at the host's lower 1-sigma radius. **Veto: companion radius > 2 R_Jup at the lower 1-sigma stellar radius.** That ceiling is a physical bound: no known planet or brown dwarf is bigger, and giants at P > 30 d are about 1.3 R_Jup or smaller. It is not tuned and doesn't count against VET-06's at most 5 thresholds. In the rule engine it is `th["size"] = True`, switched on by the tuner whenever rows carry it. Frozen DEC-20 rule 1 doesn't carry the key, so it is unchanged.

It also reports `dur_ratio`, the TLS duration over the central-transit duration of a circular orbit around that star. It is reported only: if it is ever used to veto, it uses one of the 5 thresholds.

## Result on the tune side

| Label | Peaks | Vetoed | Largest implied radius (lower 1σ) |
|---|---|---|---|
| False-positive KOIs | 12 (9 distinct KOIs) | 5 (5 KOIs: K00145.01, K00259.01, K03573.01, K03626.01, K07329.01) | 3.46 R_J |
| Confirmed planets | 52 (52 distinct) | 0 | 1.10 R_J (K01353.01) |
| Recovered injections | 89 | 0 | 0.44 R_J |
| Null false alarms | 40 | 0 | 0.35 R_J |

The nearest confirmed planet sits at 55% of the ceiling, so the margin is wide. K00145.01's host is a 7.1 R_sun giant; K00259.01's is 2.5 R_sun.

## Combined with VET-14 (tune side)
Two of VET-14's misses (K00145.01, K00259.01) are now caught, so stages 2 and 3 together reject **6 of 9** distinct tune-side false-positive KOIs: K00145, K00259, K03573, K03589, K03626, K07329. That counts VET-14 at its illustrative setting; K01020.01 and K03900.01 arrived after VET-14 was run and haven't been measured by it yet.

Still missed:
- **K00044.01** (1.2 R_J, flat-bottomed, no secondary). Its transit is 2.2× too long for its catalogued star (`dur_ratio` 2.19; confirmed planets on the tune side reach at most 1.35, and recovered injections 1.57). That points to a larger, misclassified host or an eccentric stellar companion, so a `dur_ratio` threshold is a candidate for VET-06's tuning, not a fixed bound.
- K01020.01 and K03900.01 (planet-sized, 359 d on pass 2): left for centroid and TRICERATOPS stages.

## What this means for R5
R5 needs ≥ 90% of known false positives rejected on **held-out** stars, at ≤ 5% loss of confirmed planets and injections. On the tune side, stages 1–3 now reach about 6/9 with no measured loss. R5 is **not** met. Next: tune `dur_ratio` with the other stages on sealed CAL-V, then the centroid stage.

Caveat: DR25 radii are partly photometric (errors of about 30% for some dwarfs). Berger et al. 2020 Gaia-based radii were the first choice, but VizieR was unreachable today. Switching tables is a versioned change: re-freeze, then re-measure.
