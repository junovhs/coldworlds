# Checking where the light dims

If a background star is dimming, the center of light in the camera can shift. We streamed Kepler's pixel images and measured that shift around the recorded dips. The chart shows the observations, not a pass or fail for any new signal.

![Measured row and column shifts for the known planet and three unvetted signals.](../../plots/pipe02-centroid-moments.png)

## Technical details

[Lightkurve flux moments](https://lightkurve.github.io/lightkurve/reference/api/lightkurve.KeplerTargetPixelFile.estimate_centroids.html) on the pipeline aperture, using neighboring cadences in the same quarter. Image data were streamed from AWS and not retained. The receipt preserves epochs, quarter, source path, row and column shifts and local scatter. These descriptive shifts are not equivalent to Kepler PRF difference-image localization. No 3-sigma gate is evaluated from them; no FPP or NFPP is claimed.

[Pixel-window measurements and source receipt hashes](centroid-moments.json).
