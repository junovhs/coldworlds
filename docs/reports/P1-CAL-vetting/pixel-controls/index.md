# A known planet shows what a repeatable dip looks like

Kepler’s pictures got dimmer at all 29 usable crossings of a known planet. Three much less certain signals didn’t show that same consistency. Their dips were often smaller than brightness changes outside the event, so we’re not counting any as a new planet.

![Raw aperture brightness changes during each predicted dip, compared with changes outside it. A known planet dims consistently; the three unvetted signals do not.](../../../plots/p1-cal-pixel-controls.png)

## Technical details

We used fixed periodic-search windows from sealed P1-CAL receipts, without fitting a new orbit or applying a new filter. For each event we took the mean of the bracketing Kepler pixel stacks, subtracted the in-window stack and summed finite pixels in the mission aperture. The horizontal axis uses the absolute difference between the two reference stacks. That difference is a drift diagnostic, not an uncertainty estimate or a rejection threshold.

| Signal | Bracketed / requested | Dimming / bracketed | Dimming larger than reference drift / bracketed |
| --- | ---: | ---: | ---: |
| Kepler-1026 b (KIC 4813563) | 29/31 | 29/29 | 19/29 |
| KIC 12734905 | 3/5 | 2/3 | 0/3 |
| KIC 3117123 | 3/3 | 2/3 | 1/3 |
| KIC 8331644 | 3/3 | 1/3 | 0/3 |

The known planet has a shorter period and more crossings than the unvetted signals. This comparison is illustrative, not matched calibration. The raw aperture is also distinct from the detrended, corrected time series the search used. No centroids, eclipse probabilities, candidate dispositions or predictions follow from this check.

[Per-event summary](summary.json) · [Kepler-1026 b pixel receipt](4813563.json.gz) · [KIC 12734905](12734905.json.gz) · [KIC 3117123](3117123.json.gz) · [KIC 8331644](8331644.json.gz) · [Plot and seal checks](compare.py) · [Streaming code](https://github.com/junovhs/coldworlds/blob/40a365a57a2588ba09b7f5e5973b72d1e4be0b32/src/vetting_centroids.py)
