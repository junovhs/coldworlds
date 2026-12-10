# Looking for a second dip halfway around the orbit

A pair of eclipsing stars can dim when either star passes in front of the other. For the three patterns under review, we checked whether the dips alternate in depth or whether there's another dip halfway around the orbit. The longest-period pattern, KIC 8331644, shows a small extra dip at that phase. It's a reason to inspect the light more closely, not proof of a binary or a planet.

![Odd, even and half-orbit depths for the known planet and three unvetted signals. Error bars are formal measurement errors only.](../../plots/pipe02-fixed-ephemeris.png)

## Technical details

- Fixed-ephemeris [Astropy BLS diagnostics](https://docs.astropy.org/en/stable/api/astropy.timeseries.BoxLeastSquares.html#astropy.timeseries.BoxLeastSquares.compute_stats): Lightkurve reads public Kepler photometry in memory, Wotan masks the supplied ephemeris and opposition windows during detrending, and the earlier TLS masks are replayed for later passes. Error bars do not include time-correlated noise. This does not test secondary eclipses away from phase 0.5.
- In KIC 8331644 the half-orbit depth was about 51 ppm. One verified planet control also shows a formal odd/even difference, a reason not to use this diagnostic alone as a veto.
- The known control Kepler-1026 b matches the NASA catalogue period. The archived difference-image centroid is 0.08 ± 0.12 arcsec relative to the out-of-transit position, and one Gaia DR4 source matches within 0.24 arcsec of the catalogue position. Neither measure is a new FPP result.
- [Full measurements, catalogue query and receipt hashes](fixed-ephemeris.json). No new signal clears full vetting.
