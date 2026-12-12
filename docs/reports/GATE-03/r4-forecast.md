# R4 purity forecast: where vetting has to get to (2026-12-12)

Tool: [`src/purity_forecast.py`](../../../src/purity_forecast.py), tests `tests/test_purity_forecast.py`. R4 (DEC-17) says expected false alarms must be at most 2× the expected real new planets. Both grow with the number of stars searched, so R4 is a rule about rates: the after-vetting null survival rate (main-list null stars per null curve) must be at most 2× the per-star yield of real new planets. R4 is judged on the exact one-sided 95% upper bound of the null rate, so a lucky small sample can't pass it.

## Inputs used now
- **Null rate:** vetting v1 rule 1 (DEC-20), held-out side: 6 main-list null stars in 265 null curves = **2.3%** (95% interval 0.8–4.9%; one-sided upper bound 4.4%). That is the only held-out after-vetting number so far. VET-14/15/18's later stages are pixel or shape checks; the light-curve-only ones (secondary eclipse, V shape) can act on nulls, the pixel ones (centroid, difference image) cannot, because a null curve's pixels carry no signal.
- **Real yield per star** (planning inputs, not fits): random Kepler FGK dwarfs about **1e-4** (STRATEGY-01: about 1 new P ≥ 30 d candidate per 10,000, 95% range 0–4); Kepler planet hosts about **6e-4 to 1.2e-3** (P1-HOSTS planning yield of 2–4 new among 3,521 hosts).

## Result

| Scope | Stars | Expected real new | Expected false alarms (point / upper) | Break-even null rate | Gap (point) | Fresh nulls with 0 survivors needed to show it |
|---|---|---|---|---|---|---|
| Full Kepler FGK grind | 65,267 | about 6.5 | 1,478 / 2,885 | 2e-4 | **113×** | about 15,000 |
| Kepler planet hosts (first chunk) | 3,521 | 2.1–4.2 | 80 / 155 | 1.2e-3 (low yield) | **19×** | about 2,500 |

**R4 is not met, by a wide margin.** Two consequences the plan must absorb:
1. **R3's bar is not enough for the full grind.** R3 asks ≤ 3 survivors in ≥ 3,000 null curves (rate up to about 1e-3). For random Kepler dwarfs R4 needs about 2e-4, i.e. about 15,000 fresh null curves with zero survivors to show. CAL-16's planned 1,500 fresh nulls can't demonstrate that. For the planet-host scope, R3 and R4 are about equally strict (about 2,500–3,000 curves at zero).
2. **Vetting must remove about 98–99% of null false alarms that pass the search, not 61%.** Rule 1 kills 61% of held-out null peaks. The light-curve-only stages (secondary, V shape, detrending robustness, odd/even) and a stricter score in the 300–700 d band must carry the rest; otherwise Science's band rule applies (low-reliability list or no candidates in the band) and the scope narrows.

## What would change this
- A higher real yield per star for the chosen scope (planet hosts and TTV systems first, which HOSTS-02 already plans).
- Null survival measured per period band: if survivors concentrate in 300–700 d, removing or demoting that band (Science's band rule) may bring the rest under the break-even.
- The planning yields are judgement-grade (STRATEGY-01 caveats). R4's final number must use occurrence × transit probability × measured R2 completeness × not-yet-catalogued fraction, after CAL-14.
