# Checking how often telescope noise resembles a transit

Tier A bounded instrument check (hard stop after 40 minutes, not a completion estimate). Run the existing Kepler/Wotan/TLS first pass on eight already-searched, unmodified pilot stars with brightness deviations reflected around the median. Real dips become bumps; timestamps and gaps stay put. This checks the negative-control procedure. Eight stars cannot certify a 1% false-alarm rate, nor do scores from unmodified stars give a false-alarm rate because some signals may be real.

Targets were selected by cadence-count quantile midpoints without inspecting their scores for selection. The pilot evidence JSON records exact IDs and hashes. No benchmark answers are used. The program streams raw products into memory and retains only JSON score receipts. The smoke test will not change the search cutoff.
