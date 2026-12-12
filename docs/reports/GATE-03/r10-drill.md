# R10 drill: grind stop rules on a clean chunk and two broken ones (provisional, search stage)

Produced by `python -m src.r10_drill`. **Result: passed.** Vetting v1 is not frozen, so this runs at search stage (DEC-14) with a baseline from CAL-V's tune half; it is re-run once vetting v1 is frozen.

Baseline: completeness 0.577 (317 injections at target SNR >= 10), null curves with a passing peak 0.0594 per curve (1060), new passing peaks 0.0552 per plain host (181), 20 control stars.

## clean: stop = False, fired none (expected none) ✓

- S1 quiet: 200/339 injections at SNR >= 10.0 recovered, baseline 0.58, p = 0.66
- S2 quiet: 90/1126 null curves survive vetting, budget 0.059 per curve, p = 0.036
- S3 quiet: 9 new candidates against 10.41 forecast, p = 0.71
- S4 quiet: 9 new candidates so far against a cumulative real forecast of 0.18
- S5 quiet: no clustering in epochs, aliases or channels
- S6 quiet: 0/20 controls differ from reference
- S7 quiet: environment and data products match the frozen fingerprint

## window: stop = True, fired S6, S7 (expected S6, S7) ✓

- S1 quiet: 200/339 injections at SNR >= 10.0 recovered, baseline 0.58, p = 0.66
- S2 quiet: 90/1126 null curves survive vetting, budget 0.059 per curve, p = 0.036
- S3 quiet: 2 new candidates against 6.97 forecast, p = 0.99
- S4 quiet: 2 new candidates so far against a cumulative real forecast of 0.12
- S5 quiet: no clustering in epochs, aliases or channels
- S6 FIRED: 10/20 controls differ from reference: 2164169, 2581316, 2853093, 2854914, 3103227
- S7 FIRED: 2 different search fingerprints inside the chunk; search settings or library versions differ from the frozen fingerprint

## injector: stop = True, fired S1 (expected S1) ✓

- S1 FIRED: 104/339 injections at SNR >= 10.0 recovered, baseline 0.58, p = 2e-12
- S2 quiet: 90/1126 null curves survive vetting, budget 0.059 per curve, p = 0.036
- S3 quiet: 9 new candidates against 10.41 forecast, p = 0.71
- S4 quiet: 9 new candidates so far against a cumulative real forecast of 0.18
- S5 quiet: no clustering in epochs, aliases or channels
- S6 quiet: 0/20 controls differ from reference
- S7 quiet: environment and data products match the frozen fingerprint

