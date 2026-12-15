# CW-CR-017 Stage 3B Deep Vetting Report (`TOI 2270.01`, `TOI 2298.01`, `TOI 2263.01`)

- **Authority:** CW-CR-017 (Q24); full machine-readable dossier: [phase3b-results.json](phase3b-results.json)
- **Outcome:** **`2 / 3` REJECTED** (`TOI 2270.01`, `TOI 2263.01` — off-target background blends & eliminated aliases); **`1 / 3` SOLE SURVIVOR — QUARANTINED** (`TOI 2298.01`, `planet_candidate: false`).

## Summary Table

| Target | Tmag / Dist | Localization (TPF Diff Image) | Gaia DR4 100″ | Common-Mode (30-star) | Disposition |
|---|---|---|---|---|---|
| **TOI 2270.01** (`TIC 198178505`) | `7.73` / `94 pc` | `S56`: `44.1″` (`105σ`); `S75`: `20.6″` (`49σ`) — **OFF-TARGET** | `RUWE=0.944`, 2 viable | n/a (rejected) | **REJECTED** (off-target blend; `173.8 / 86.9 / 57.9 d` aliases all eliminated at `>=95%` inj) |
| **TOI 2263.01** (`TIC 159400561`) | `9.71` / `100 pc` | `S14`: `47.8″` (`6.6σ`); `S75`: `22.2″` (`13.8σ`) — **OFF-TARGET** | `RUWE=0.989`, 2 viable | n/a (rejected) | **REJECTED** (off-target background blend on both events) |
| **TOI 2298.01** (`TIC 229608594`) | `11.19` / `84 pc` | `S24` (Cam3 CCD1): **`1.08″` (`0.42σ`)**; `S56` (Cam4 CCD2): **`3.55″` (`1.48σ`)** — **ON-TARGET** | `RUWE=1.009`; 3 viable all `18.8″–58.6″` away (`>6σ` excluded) | **`3 / 30`** `>=3σ` (`max=6.2σ`, flag triggered) | **QUARANTINED SURVIVOR** (`investigated signal`, `planet_candidate: false`) |

## TOI 2298.01 Surviving Aliases & Quarantine Details

- **Events:** `S24` (`BTJD 1960.0342 ± 0.0060`, `2,286 ppm`, `6.46 h`, `1.08″` on-target) & `S56` (`BTJD 2839.4875 ± 0.0110`, `1,609 ppm`, `7.37 h`, `3.55″` on-target, `SAP/PDC = 0.994`, flat-bottomed `ing = 0.04`, `bkg = 0.21σ`, `0` inverted triggers across 18 sectors).
- **Surviving aliases (`50–1000 d`):** **`879.46 d` (`n=1`)**, **`439.73 d` (`n=2`)**, **`293.15 d` (`n=3`)**, and **`146.58 d` (`n=6`, which shows a `+3.36σ`, `1,070 ppm` dip hint right at the predicted `S83` epoch `BTJD 3572.37`!)**. Eliminated at `>= 95%` local injection recovery: `219.87 d`, `175.89 d`, `125.64 d`, `109.93 d`.
- **Quarantine item:** `S56 Cam4 CCD2` 30-star same-detector check yielded `3 / 30` stars with `>= 3σ` same-sign excursions (`max = 6.2σ`), hitting Science's `>= 3` quarantine threshold. Resolve the `S56` common-mode flag + inspect the `S83` (`146.58 d`) dip in pixels before committing to the 508-star null calibration.
