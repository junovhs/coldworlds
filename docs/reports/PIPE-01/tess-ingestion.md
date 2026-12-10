# TESS stream smoke test

Scheduled checkpoint: 2026-12-09 14:00 UTC. TIC 309792357, SPOC Sectors 1, 4 and 5: 48,395 usable PDCSAP cadences streamed from stpubdata and decoded by Lightkurve 2.6.0 without FITS files on disk. IDs, sectors and BTJD time format were asserted. Kepler read remained at 469 cadences for the previously verified quarter.

The first TESS attempt exposed a Lightkurve filename-membership check after Astropy closed the in-memory stream. The shared bounded buffer now preserves the source filename for that check, and the live rerun passed. A listing probe of Sectors 1–5 found at least one standard SPOC light curve for only three of the eight frozen TESS hosts, so this listing is not the full benchmark target selection. The plot shows sector envelopes, not continuous observing windows or transits.

No detections, controls scored, or Homebox dispatch.
