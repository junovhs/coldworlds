# VET-14: vetting stage 2, eclipsing-binary checks (tune side only)

Code: [`src/vetting_eb.py`](../../../src/vetting_eb.py), tests `tests/test_vetting_eb.py`. Receipts: [`vet14-tune-eb.json`](vet14-tune-eb.json) (known and false-positive KOIs), [`vet14-tune-eb-inj.json`](vet14-tune-eb-inj.json) (recovered injections). Only **tune-side** stars (the fixed hash split of `src.vetting_tune.side`) were measured. Nothing here is a frozen threshold. The thresholds are among VET-06's at most 5 and are tuned on sealed CAL-V.

## What it measures
For a DEC-14-passing peak, on the light curve the search saw (same products, 30-min bins, Wotan biweight 3 d; injections rebuilt with the planted signal as CAL-20 does). Earlier passes are masked, and so are later passes at a different period, so a sibling planet can't pose as a secondary eclipse. A later pass at the *same* period stays in, because it may be this signal's own secondary.

- **Secondary eclipse** (`sec_snr`): the deepest phase-folded dip over phases 0.2–0.8 at the primary's duration, against the robust scatter of every window in the same scan. Red noise raises all windows alike, so the scale is the star's own.
- **V shape** (`dchi2_v`): a trapezoid fit to the folded primary. chi2 of the best V (ingress fraction 0.5) minus the best flat-bottomed fit (ingress fraction ≤ 0.25). Negative means a V fits better.

## Result on the tune side (CAL-V receipts as of 2026-12-11 ~17:00 UTC)
Flag = `sec_snr >= 20` or `dchi2_v <= -100` (illustrative; any setting from 20–50 and 25–100 gives the same counts):

| Label | Flagged |
|---|---|
| False-positive KOI peaks | 5/10 (4 of 7 distinct KOIs: K03573.01, K03589.01, K03626.01, K07329.01) |
| Confirmed-planet peaks | 0/37 (highest `sec_snr` 3.8, lowest `dchi2_v` −3.8) |
| Recovered injections | 0/66 (highest `sec_snr` 10.1, lowest `dchi2_v` −1.0) |

Kepler-460 b (K03791.01) scored `sec_snr` 31 in a first run because Kepler-460 c transits at exactly half its period. Masking other-period passes brought it to 3.8. That fix is covered by `test_later_pass_masked_only_at_a_different_period`.

## What it misses
K00044.01, K00259.01 and K00145.01 have no visible secondary and flat-bottomed primaries. All three carry the archive's stellar-eclipse flag, and what gives them away is size: 1–2% depths and long durations that imply a large host or companion. That needs stellar radii, so it is **VET-15** (implied companion size, a physical ceiling rather than a tuned threshold). The TLS odd/even statistic didn't separate them (VET-14 issue), so it isn't used.

## What this means for R5
Stage 1 (DEC-20) rejected 1/9 tune-side false-positive KOIs. Stage 2 adds 4 more distinct KOIs at no measured cost to confirmed planets. R5 needs ≥ 90% on held-out stars; with VET-15, centroids and TRICERATOPS still to come, R5 is **not** met.
