# The halfway dip didn’t repeat consistently

We checked the same star one orbit at a time. It got dimmer halfway through two cycles, but slightly brighter in the third. That’s why the dip we saw in the combined record isn’t enough to call this an eclipse.

![Per-cycle brightness measurements. Two halfway windows dim and the third brightens.](../../../plots/p1-cal-individual-dips.png)

## Technical details

KIC 4358823; fixed 449.76-day period and original midpoint/duration. The [stacked check](../halfway-dips/index.md) measured a positive halfway depth. This follow-up retained each cycle separately and required at least three usable cadences inside and on both sides, with local reference bands one to two durations from the midpoint. Astropy BoxLeastSquares measured depths on the Wotan-detrended, Lightkurve PDCSAP values without refitting the period.

| Window | Midpoint (BKJD) | In-window measurements | Depth (ppm; formal error) |
| --- | ---: | ---: | ---: |
| primary | 260.65 | 48 | +5242 ± 43 |
| halfway | 485.53 | 56 | +1290 ± 34 |
| primary | 710.41 | 52 | +4630 ± 38 |
| halfway | 935.28 | 55 | +577 ± 39 |
| primary | 1160.16 | 45 | No local baseline |
| halfway | 1385.04 | 56 | -162 ± 38 |

The Lightkurve pixel-moment diagnostic had bracketed coverage in 4/6 windows, with a largest descriptive shift of 0.0034 pixels. Different Kepler quarters project onto different detector orientations. These shifts are not a significance-calibrated difference-image localization, so there is no three-sigma centroid verdict. The varying depths and uncalibrated noise leave this signal unresolved.

[Per-event photometry](photometry.json) · [Pixel diagnostics](pixel-moments.json) · [Photometry and centroid code](https://github.com/junovhs/coldworlds/tree/db00a479863427c589a758ca6d0f2f8a144e208e/src) · [Plot code](plot_events.py).
