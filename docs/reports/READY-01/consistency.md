# Noise makes one or two dips. Planets make every dip.

We flipped the brightness records of 66 Kepler stars, so real dips became bumps. Whatever the search still "found" is noise. **62 of 66 flipped records crossed the old cutoff (SDE 7). No single cutoff fixes this:** the strongest noise reached SDE 43, about where real planets start.

What separates them is how the signal is spread. A real planet dims its star every time it passes in front. Noise that the search stitches into a "repeating" signal rests on one or two strong events, with the other windows carrying almost nothing. Requiring **at least 3 dips that each carry their share of the signal**, plus SDE ≥ 12, let **0 of 66** noise records through and kept **23 of 26** planted planets the search had found. **On the blind test of 20 known planets it still scores 18/20**, the same as before.

![Search score against the number of dips that carry their share of the signal](../../plots/ready01-consistency.png)

## What this does and doesn't show

- **It's a tuned result, not a validated one.** The rule was chosen looking at these same 66 noise records and 26 injections. Zero of 66 caps the false-alarm rate at about 4.4% per star (95% confidence), not the 1% target. Confirming it needs a fresh flipped sample of about 300 stars (zero passing would cap it near 1%). At about 100 s per star on 16 workers that's roughly 30 minutes, a tier-A run.
- **Two-transit signals are out of reach of this rule by design.** The three planted planets it loses (periods 574–591 d) each had exactly two transits. Noise lives in the same place (the column at 2 on the chart). These go to the two-dip route (P1-TDUO style pair matching plus vetting), not the periodic rule.
- **On the 66 unflipped pilot stars**, 8 have a peak that passes. Three of them sit near 370 d, the Kepler spacecraft's orbital period (372.5 d), a known source of artefacts. A period veto there belongs in the cheap vetting filters (PIPE-02). The other five (including KIC 10274244 at 41.1 d, SDE 67) are unvetted and may be known objects. None is a candidate until vetted.
- **Runtime.** The search stops at the first pass below threshold. At SDE 12 the pilot stars would have run 1.8 TLS passes on average instead of 4.9, which should cut the 673 s per star measured under load to roughly 350–400 s. That still has to be measured on a re-pilot.

## Technical details

- Rule: `src/transit_consistency.py`. Per-transit SNR from TLS (`snr_per_transit`). Windows with SNR exactly 0 have no data and are ignored. A transit is "good" when SNR ≥ 0.5 × (total SNR / √n). Pass: SDE ≥ 12, ≥ 3 good transits, and good ≥ 75% of transits with data. Test: `tests/test_transit_consistency.py`, a regression on the receipts below.
- Noise: first-pass TLS (Wotan biweight 3 d, 30–1,000 d) on median-reflected flux, from 8 smoke + 58 extension stars (every eligible unmodified pilot star with ≥ 8 products and ≥ 20,000 measurements). [Extension receipts](inverted-extension/), [smoke receipts](inverted-smoke-results.json).
- Injections: the 30 planted signals of the 96-star pilot. 26 were found at the injected period (±1%) and 4 weren't found by any pass. Peaks extracted to [consistency-inputs.json](consistency-inputs.json) with the SHA-256 of each source receipt, matching [pilot-sde.json](pilot-sde.json).
- Bench: **18/20 on attempt 4**, a fresh blind search with this rule, the same as before and with the same two misses. All 14 periodic recoveries pass it. See [attempts](../P1-CTRL-01/attempts.md) (attempt 3 was void because old receipts lacked the per-transit fields).
