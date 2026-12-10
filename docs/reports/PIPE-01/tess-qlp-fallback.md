# TESS QLP fallback for TIC 453147896

Scheduled checkpoint: 2026-12-09 16:00 UTC. The MAST positional query within 30 arcsec returned HLSP rows for this exact TIC even though the standard SPOC target query did not. The positional result included a neighboring TIC; it was excluded by the exact FITS target ID check. All five matching MIT QLP sectors returned by the HLSP query (7, 33, 71, 72, 87) were available on stpubdata. No transit times or periods were used to select sectors.

Lightkurve 2.6.0 decoded 35,850 usable BTJD cadences across five products. The raw FITS were held in bounded memory only. The two-minute SPOC path and this FFI product path have different cadence and processing; preserve provenance and don't treat them as interchangeable in a science receipt.

Reproduce by calling `qlp_lightcurve_keys(453147896, sector)` and `read_qlp_sector(key)` in `src.tess_stream` for each listed sector. Receipt contains exact object keys. Archive reference: https://registry.opendata.aws/mast-qlp/

This resolves the missing-host archive path only. No transit detection, control scoring or Homebox dispatch.
