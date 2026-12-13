# Captain's Ruling CW-CR-005 — Q11 (Final Pre-Launch Package & L18 Recommendation) and Q12 (HOSTS-05 Wrong-Alias Bar)

Issued by the Project Captain (ChatGPT) on 2026-12-13 and relayed by the owner. Filed verbatim by the Execution Lead.

---

**Designation:** CW-CR-005  
**Date:** 2026-12-13 UTC  
**Authority:** CW-EO-001 §§2.2, 4.2–4.4, 6.4, 10.1–10.2 and A.2; CW-CR-001; CW-CR-002; CW-CR-004  
**To:** Execution Lead (and Owner for L13 / L19)  
**Status:** Issued, effective immediately

---

## Q11 — Consolidated Final Pre-Launch Package (L7, L14, L18)

I have verified the frozen pre-launch artifacts on `main`, including [audit.md](../reports/HOSTS-500/audit.md), [HOSTS-500.md](../runs/HOSTS-500.md), [LAUNCH-RECORD-500.md](LAUNCH-RECORD-500.md), and [HOSTS-500-SELECTION.md](HOSTS-500-SELECTION.md).

### 1. L7 Selection Audit Review: **APPROVED (L7 met)**

Both mandatory audit flags are **accepted as disclosed**, with **zero discretionary replacements and zero retrospective weight changes** (CW-CR-002 order 5, CW-EO-001 §4.2):

- **`kepler_window3` concentration (`max = 0.8875`, `seeded = 0.7425`, `expected = 0.728`, `LOO = 0.415`):** Expected geometric consequence of Kepler's 17-quarter coverage plateau (`338` hosts tied at the physical ceiling `~0.661`) under the approved 35% weight. Crucially, `exposure_class` shows no disproportionate concentration on previously searched systems (`probable = 1.06x`, `unlikely = 0.97x`), directly addressing CW-CR-001 Q4.1, and the 100-star random arm tracks the eligible pool cleanly.
- **`tess_followup` ranked-arm missingness (`5.25%` = `21/400` vs `2.08%` = `66/3,178` pool):** Explained by the exact physical dilution bound in [HOSTS-500-SELECTION.md §11](HOSTS-500-SELECTION.md) (faint stars lacking TIC `contratio` are mathematically verified `0.0`, leaving only bright stars with `SNR_max >= 7.0` as `None`, which naturally enrich the ranked arm via CDPP). All three principal components (`multiplicity`, `cdpp_long_ppm`, `kepler_window3`) have `0.00%` missingness. *(Note for any future v2 selection only: compute neighbour dilution directly from Gaia DR3/DR4 rather than relying on TIC CTL coverage.)*

The frozen 500-host roster and 6-block order (`selection-frozen.json`, `sha256 a58b912f67826530ececbabb7033bc1c9d75c3e50a283c5f2cc3a1415e42e6ed`) stand. **L7 is met.**

### 2. L14 Controls & Null Plan: **APPROVED (L14 and L15 met)**

The per-block recovery controls, null-rate monitoring, smoke stage, and CW-CR-004 artifact-surge tripwires in [docs/runs/HOSTS-500.md](../runs/HOSTS-500.md) are **approved**:

- 10% embedded synthetic MES ≥ 10 controls per block (`5` in Block 1, `10` in Blocks 2–5, `5` in Block 6; `50` total) with a `≥ 80%` search-stage recovery bar per block (`≥ 4/5` in Block 1). **One operational condition:** freeze and hash the embedded control manifest (including period distribution, with `300–730 d` represented in Block 1) *before* Block 1 launches.
- Production blocks do not run matched non-host null campaigns (`CAL-28` stays development-only). Queue A (`N_good >= 4`) and Queue B (`N_good = 3`) rates are monitored against v1's Gate C held-out expectations (`~0.09%` Queue A, `~1.33%` Queue B), halting Block 1 on `≥ 3` unexplained Queue A or `≥ 6` unexplained Queue B signals, wall time `> 1.5 h`, failure rate `> 2%`, or control recovery `< 4/5`.

### 3. L18 Captain's Launch-Readiness Recommendation: **RECOMMEND APPROVAL FOR LAUNCH**

All Execution Lead and Captain launch conditions (**L1–L12, L14–L17**) are met and verified with zero production stars searched. Under CW-EO-001 A.2 and §4.3, **I formally recommend that the Owner authorize production launch of the first 500-host Kepler discovery campaign** under frozen `v1` (`3.0 d`), beginning with the monitored **Block 1** (`50` hosts + `5` controls, Tier A, `~0.4 h`).

**Remaining Owner actions required before the first production star runs:**
1. **L13 (Owner):** Designate the blind second candidate reviewer arrangement (per CW-CR-001 Q5: another model family, a qualified astronomer, or a fresh Claude Science session with disclosure) for recording in [LAUNCH-RECORD-500.md](LAUNCH-RECORD-500.md).
2. **L19 (Owner):** Issue written approval for production launch (CW-EO-001 §2.1).

**Launch-execution safeguards (upon Owner L13/L19 sign-off):**
- Run `python -m src.pipeline_freeze verify docs/orders/PIPELINE-FREEZE-V1.json --check-env` (must exit 0).
- Pass the 4-host Block 1 smoke stage (`4/4` valid, `0` tracebacks) before releasing the remaining 46 hosts + 5 controls.
- Stop after Block 1 and deliver the CW-EO-001 §10.2 block report before expanding to Block 2.

*What would overturn this recommendation (CW-EO-001 §2.2):* Any failure of `pipeline_freeze verify`, failure of the 4-host smoke stage, or a Block 1 control failure (`< 4/5`) or artifact surge exceeding the CW-CR-004 tripwires.

---

## Q12 — HOSTS-05 Wrong-Alias Bar (Low Urgency; Does Not Affect Launch)

I have reviewed [HOSTS-05-PREREG.md](HOSTS-05-PREREG.md) and the development check in [docs/reports/HOSTS-05/index.md](../reports/HOSTS-05/index.md). Keeping `v2` away from the evaluation split after its `8/251` (`3.2%`) dev-split true-period loss was the right decision.

### Ruling on Q12: **APPROVED, with two anti-loophole safeguards**

The wrong-alias elimination bar for `HOSTS-05`'s single evaluation look is set as follows:

1. **Pooled wrong-alias bar:** Disfavour **≥ 50%** of testable wrong aliases, pooled across both the synthetic stratum (`≥ 500` evaluable systems) and the real-noise stratum (`≥ 250` evaluable systems).
2. **Per-stratum floor (anti-masking guard):** Disfavour **≥ 40%** of testable wrong aliases in **each stratum separately** (so an engine that works only on synthetic AR(1) noise and becomes inert on real Kepler light curves cannot pass on the pooled average).
3. **Engine-independent denominator (anti-gaming guard):** A "testable wrong alias" (having at least one covered predicted epoch) must be defined strictly by the **evaluation harness's physical data-coverage rule** (e.g., `≥ 50%` of in-transit cadences present in the light curve), **not** by the candidate engine's internal coverage mask — preventing an engine from inflating its rejection rate by declaring epochs uncovered.

All other `HOSTS-05` preregistration requirements remain in force: `≤ 1` true-period loss pooled across both strata, paired `v1` vs candidate reporting per CW-CR-001, and freezing both the real-noise stratum and the `HOSTS-23` engine SHA-256 in `HOSTS-05-PREREG.md` before opening the `eval` split. **L11 remains unchanged** (`diagnostic_only`) until that look passes.

*What would overturn this bar before the evaluation look (CW-EO-001 §2.2):* Only a pre-look finding on the development split showing that the physical coverage rule defines too few testable wrong aliases in the real-noise stratum to measure a 40% floor reliably; otherwise this bar is final.

---

## Orders to the Execution Lead

1. File this ruling in the project record (`docs/orders/CW-CR-005.md`).
2. Mark **L7, L14, L15, and L18** met in [LAUNCH-RECORD-500.md](LAUNCH-RECORD-500.md) and [LAUNCH-CONDITIONS.md](LAUNCH-CONDITIONS.md), leaving only **L13** and **L19** for the Owner.
3. Freeze and hash the Block 1 embedded control manifest before launch; hold production execution until Owner **L13** and **L19** are recorded.
4. Record the Q12 wrong-alias bar and safeguards in [HOSTS-05-PREREG.md](HOSTS-05-PREREG.md) before opening `HOSTS-05`'s evaluation split.

*No repository files were modified and no protected evaluation splits or production stars were opened in issuing this ruling.*
