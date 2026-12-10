# Kepler’s images show why it’s hard to pin down these dips

We compared Kepler’s pictures during four possible events with pictures taken just before and after. The two halfway dips showed light loss in the brightest pixel, but the picture was changing outside the dips too. We can’t yet tell whether the signal came from this star or one close to it.

![Four rows of Kepler pixel maps compare brightness changes during each event with drift in the neighboring reference images.](../../../plots/p1-cal-pixel-differences.png)

## Technical details

KIC 4358823, fixed 449.76-day ephemeris; no period fitting. Positive values in the left column show light loss relative to the mean of the two reference stacks. The right column shows after minus before as a drift diagnostic, not an error bar. Windows are one duration wide for the event and one to two durations from the midpoint for each reference; at least three finite samples per pixel per stack are required. Four of six windows had both reference images; Q3 and Q12 lacked one side. These are streamed Kepler target-pixel FLUX values, not the corrected PDCSAP series used in the [photometry check](../individual-dips/index.md). The Q7 primary has little net pipeline-aperture loss in this raw, locally differenced image (+3.70 e⁻/s), while its before/after aperture sum changed by −296 e⁻/s. A single bright pixel is not a centroid; no calibrated offset, significance or Stage 3 decision is inferred.

[Pixel matrices, input digest and S3 keys](difference.json) · [Plot code](plot_differences.py) · [Streaming diagnostic code](https://github.com/junovhs/coldworlds/blob/40a365a57a2588ba09b7f5e5973b72d1e4be0b32/src/vetting_centroids.py) · [Kepler TCERT vetting guide](https://exoplanetarchive.ipac.caltech.edu/docs/KSCI-19105-002.pdf).
