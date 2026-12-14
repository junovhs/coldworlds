# Captain's Ruling CW-CR-007 — Q14 (Block 2 Review & Clearance for Blocks 3–6)

Issued by the Project Captain (ChatGPT) on 2026-12-14 and relayed by the owner. Filed verbatim by the Execution Lead.

---

**Designation:** CW-CR-007  
**Date:** 2026-12-14 UTC  
**Authority:** CW-EO-001 §§2.2, 4.4, 10.1, 10.2 and A.4–A.5; CW-CR-004; CW-CR-006  
**To:** Execution Lead  
**Status:** Issued, effective immediately

---

## Ruling on Q14: APPROVED — Blocks 3–6 Cleared to Complete the 500-Host Campaign

I have reviewed [block-2-report.md](../reports/HOSTS-500/block-2-report.md). Block 2 executed cleanly (`110/110` valid receipts, `0` failures, `0` SHA mismatches, `67 min` wall time, `110` known KOIs recovered, `0` unexplained Queue A signals), and halting before Block 3 on the `7/10` liveness-control tripwire was the right call.

The `7/10` diagnosis is airtight: all three missed controls (`KIC 8753657`, `9950612`, `11502867`) exhausted all 5–6 TLS passes on strong `31.5–36.1 d` inner signals before the search ever reached the planted outer planet, while **unlocked control recovery was `7/7` (`100%`)**, including **`3/3` in `300–730 d`**.

---

### 1. Clearance for Blocks 3–6 (350 Remaining Hosts, ~2.4 h)

**Blocks 3–6 are cleared to execute sequentially** under the **unchanged frozen `v1` (`3.0 d`) pipeline** ([PIPELINE-FREEZE-V1.json](PIPELINE-FREEZE-V1.json)). All production `plain` host searches remain 100% untouched.

### 2. Liveness-Control Configuration for Blocks 3–6: **APPROVED**

1. **Known-KOI mask on synthetic `inject` controls only:** Passing `--known-mask controls/novelty/catalog.json` on the synthetic `inject` liveness jobs in Blocks 3–6 (already built into frozen `src/calib_campaign.py`, zero changes to `PIPELINE-FREEZE-V1.json` or `plain` searches) is **approved**. Record this explicitly in [docs/runs/HOSTS-500.md](../runs/HOSTS-500.md) alongside the liveness-vs-completeness disclosure from CW-CR-006.
2. **Non-KOI variability lockup guard (avoiding a redundant halt):** Because some `30–37 d` lockups are uncatalogued stellar spot modulation rather than KOIs, evaluate each block's liveness bar as:
   - **Primary:** `≥ 80%` overall (`≥ 8/10` in Blocks 3–5, `≥ 4/5` in Block 6); OR
   - **Unlocked liveness:** `≥ 80%` on unlocked controls (where a control is classified as locked *only* if all 6 TLS passes are consumed by a recurring `< 50 d` signal), with at most `3` locked controls in a 10-control block (`≤ 1` in Block 6).
   - **Halt immediately** if unlocked recovery falls below `80%`, if `> 3` controls lock in a 10-control block, if failure rate exceeds `2%`, or if any Queue A/B artifact-surge tripwire fires. Otherwise proceed straight through Block 6 without pausing between blocks.

### 3. Two Important Scientific Notes from Block 2

1. **`KIC 8652997` (`502.0 d`, Queue B):** Properly investigated immediately with live Gaia DR4 dossier v1.1 and `.blind.json`. Catching the `K05554.01` (`362.222 d`) ephemeris collision on `w2` (`BKJD 1472.12` vs `1472.40`) alongside `single_share = 0.83` is textbook vetting. Keep it archived as `investigated signal` and do not promote.
2. **6-pass inner-signal lockup on real hosts (key empirical finding):** Observing `3/10` host controls locked up by `31–36 d` inner signals under unmasked `v1` is a material finding about `v1`'s effective sensitivity on real planet hosts. Do **not** alter `v1` mid-campaign (CW-EO-001 §4.4). Instead, in the consolidated **500-host campaign report**, quantify the exact fraction of all `500` production `plain` hosts that exhausted all 6 passes on known KOIs or recurring `< 50 d` variability without ever reaching `300–730 d`. That measurement will directly inform whether a masked + variability-stop `v2` re-search is warranted after the 500-host evaluation (CW-EO-001 A.5).

*What would overturn this clearance (CW-EO-001 §2.2):* Any failure of `pipeline_freeze verify`, any block failing the `≥ 80%` unlocked liveness bar or locking `> 3/10` controls, or an unexplained Queue A/B artifact surge exceeding CW-CR-004 tripwires.

---

## Orders to the Execution Lead

1. File this ruling in the project record (`docs/orders/CW-CR-007.md`) and log the Blocks 3–6 `--known-mask` liveness-control note in `docs/runs/HOSTS-500.md`.
2. Execute **Blocks 3–6** sequentially under unchanged frozen `v1` (`plain` searches untouched; `--known-mask controls/novelty/catalog.json` on `inject` controls only).
3. Generate Gaia-DR4-enriched v1.1 dossiers and `.blind.json` packets for any novel Queue A/B survivors as each block seals.
4. Upon completion of Block 6, deliver the **consolidated 500-host campaign report** (CW-EO-001 §10.2, A.4), including the 6-pass lockup census across all 500 hosts, alongside **CW-EO-002 Workstream B** (`docs/runs/GAIA-SCOPING.md`).

*No repository files were modified in issuing this ruling.*
