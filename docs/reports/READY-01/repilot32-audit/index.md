# The search ran faster, but strained the computer

All 32 Kepler star searches finished without an error. Each worker took about **335 seconds per star**, down from 673 seconds in the earlier pilot. These were different sets of stars, so the result does not isolate how much each change helped. The computer's load reached **41.32**, above our limit of 24. The larger calibration run should not start yet.

![The computer's one-minute load crosses the readiness limit of 24.](../../../plots/ready01-repilot-load.png)

## Technical details

- Sixteen workers finished in 13 min 44 sec. Target IDs, SHA-256 and all 32 receipts verified. Three of four planted signals recovered (all three above 1,000 ppm); 1 of 28 stars without planted signals passed DEC-14. Neither figure is a survey false-alarm rate.
- The [pilot checker](pilot-check.json) passed its own criteria, but does not check machine load. The separate load requirement failed. The old SDE-only count in the seal is not the DEC-14 pool.
- [Audit](verification.json), [load samples](load.log), [sealed bundle](receipts.jsonl.gz), [seal](sealed.json).
