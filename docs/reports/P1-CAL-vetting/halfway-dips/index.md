# One Kepler signal has a second dip worth checking

We measured halfway between the predicted dips for four long-period signals. One showed a second drop in brightness. Two stars eclipsing each other can make this pattern, but we need to check the individual dips and where the light is coming from. The other three were near zero at this specific point in their cycles. That does not rule out eclipses elsewhere in the orbit.

![Four halfway-depth measurements. The 450-day signal shows a positive depth while the other three cluster near zero.](../../../plots/p1-cal-halfway-dips.png)

## Technical details

| Kepler star ID | Nominal period (days) | Primary depth (ppm) | Halfway depth (ppm; formal error) |
|---|---:|---:|---:|
| 11548780 | 331.22 | 476 | -14 ± 27 |
| 5179711 | 399.32 | 249 | -9 ± 14 |
| 4358823 | 449.76 | 4461 | 856 ± 17 |
| 5535890 | 460.03 | 418 | 6 ± 23 |

The four previously unmeasured long-period signals were taken from the [initial screen](../index.md). The driver streamed the Kepler PDCSAP files through Lightkurve, detrended with Wotan, and used Astropy BoxLeastSquares at each peak’s **fixed** period, midpoint and duration. Earlier search passes were masked where applicable; no new period search was performed. Formal errors assume independent measurements and should not be treated as calibrated significance. Compare individual events and examine the pixel data before interpreting KIC 4358823. Zero signals cleared full vetting.

[Measurements and hashes](fixed-ephemerides.json) · [Photometry code](https://github.com/junovhs/coldworlds/blob/694a359c7902c4945394f22fdd72438d8ff5c58f/src/vetting_photometry.py) · [Plot code](plot_depths.py).
