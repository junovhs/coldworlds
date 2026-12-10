# The old alarm still goes off after we flip the dips

We turned dimmings into brightenings in 66 archived Kepler brightness records. The old search cutoff still flagged **62 of the 66 flipped records**, versus **61 of the 66 originals**. A strong score alone doesn't tell us whether a planet is repeatedly blocking the light.

![Paired first-pass search scores for 66 Kepler stars. The old cutoff was crossed by 61 originals and 62 flipped copies.](../../plots/ready01-flipped-pilot-audit.png)

This does not measure the full survey's false-alarm rate. Flipping light also turns natural brightenings and instrument effects into dips. We're checking whether a stricter rule can reject these patterns without losing real planets.

## Technical details

- One first pass, not the full multi-pass pipeline. Wotan biweight detrending (3 days), median reflection of normalized flux, TLS search over 30–1,000 days. The strongest flipped score was 43.24, versus the old cutoff of 7.
- All 66 unmodified stars from the existing 96-star pilot: eight previously reported plus 58 newly completed checks. IDs, expected exits and receipt hashes match. These are not additional production stars.
- [Paired data and SHA-256 fingerprints](flipped-pilot-audit.json).
