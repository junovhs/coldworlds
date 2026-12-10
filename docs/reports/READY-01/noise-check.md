# Flip the dips, and the alerts keep coming

We flipped the brightness changes in eight Kepler records. A planet's dip becomes a bump, but the gaps and timing stay the same. **7 of 8 flipped records still triggered our starting cutoff.** That is a strong warning against using the cutoff on its own. It isn't a survey-wide false-alarm rate: flipping also turns stellar brightenings into dips, and eight stars are too few to measure a one-in-a-hundred event.

![Paired scores before and after flipping each record](../../plots/ready01-inverted-smoke.png)

## Technical details

- First-pass TLS after Wotan detrending; sign reflection around the median, with timestamps and gaps preserved. The eight targets were chosen by cadence-count quantiles from the unmodified pilot, not by their scores.
- SDE at least 7: 7/8; largest inverted score 30.38. Mean wall time under eight-worker load: 85.9 seconds per target. No new cutoff chosen; no benchmark rescore.
- [Score receipts and input provenance](inverted-smoke-results.json) · [Original pilot](../P1-KEP-01/readiness-pilot.md). The same check is running on the remaining 58 eligible pilot stars.
