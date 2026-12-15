# `TOI 2298.01` (`TIC 229608594`) Sector 24 Archival Diagnostic Audit

- **Receipt:** [toi2298-s24-audit.json](toi2298-s24-audit.json) (`61.6 s`)
- **S24 Spacecraft Telemetry (`Cam3 CCD1`, `BTJD 1960.0342`):** **`194 / 194` `QUALITY == 0`**, `0` straylight flags, `0` momentum dumps within `±2 d`, `POS_CORR = 0.11σ / 0.06σ`, `MOM_CENTR = -0.01σ / +0.01σ`, `SAP_BKG = 0.74σ` — **100% spotless**.
- **S24 30-Star Same-Detector Common-Mode (`S24 Cam3 CCD1`):** **`2 / 30`** `>= 3σ` (`veto_triggered_ge_3: False`) — **CLEAN PASS**.
- **S24 Pixel / OOT Centroid Audit:**
  - Aperture OOT centroid vs target WCS is **`1.61″` (`0.08 pix`)** — dead-on target (confirming the earlier `9.49″` 2D Gaussian OOT fit offset was a PSF-wing fit artifact, not an off-target blend).
  - Target core pixel drops by **`2,028.4 ppm`** (`2.525 e-/s` vs `0.126 e-/s` outside aperture — `20×` stronger on the target pixel).
- **Remaining Astrophysical Caveat (`S24` vs `S56` depth):** `S24` (`2,267 ppm` PDC / `1,814 ppm` SAP) remains ~40% deeper than `S56` (`1,603 ppm` PDC / `1,157 ppm` SAP) at nearly identical `CROWDSAP` (`0.941` vs `0.941`) and `FLFRCSAP` (`0.804` vs `0.852`). An **eccentric eclipsing binary (unequal primary vs secondary eclipse)** or starspot crossing remains open until radial velocities or the **`2027-02-15 07:37:27 UTC`** prospective transit test.
