# HOSTS-05 preregistration: the orbital-alias engine's near-threshold gate

**Status: DRAFT v1, 2026-12-13 (Execution Lead).** Frozen parts: the generator and scoring code in
[`src/alias_eval.py`](../../src/alias_eval.py) (protocol string `HOSTS-05-PREREG v1`), the v1 baseline
[`src/alias_engine_v1.py`](../../src/alias_engine_v1.py), the split rule and the true-period bar. **Open before the look:**
the wrong-alias bar (§5.2, proposed to the Captain), the real-noise stratum (§3.2, not built yet) and the engine under
test (§2). The evaluation split is not opened until all three are fixed and recorded here with hashes.

Sources: the 2026-12-13 outside review ([record](../runs/REVIEW-2026-12-13.md)), CW-CR-001 (paired v1 vs v2),
CW-EO-001 §3.3 and §6, Ishoo HOSTS-05.

## 1. Question
When a star shows a few near-threshold transit-like events, does the alias engine keep the true orbital period
(almost never wrongly excluding it), and does it still rule out a useful share of wrong periods? Until this gate
passes, alias exclusions stay diagnostic: no exclusion removes a signal or a period from any dossier.

## 2. Engines
- **Baseline:** v1 (withdrawn, git `f2214f7`), restored unchanged as `src/alias_engine_v1.py`.
- **Under test:** the engine version frozen by SHA-256 in this file before the look. v2 (`src/alias_engine.py` at
  this commit) is **not** a valid choice: it fails the development check (§7). A corrected version is HOSTS-23.
- Both engines get identical inputs per system: the selected event times, the duration estimate, and one depth and
  depth error (v2's `measured_depth` over the selected events).

## 3. Test systems
### 3.1 Synthetic stratum (built)
Deterministic in (split, index): seed = first 16 hex digits of sha256(`HOSTS05|<split>|<index>`). Splits `dev`,
`eval`, `stress` never share a seed (tested). Per system: Kepler-like grid 0-1,470 d at 29.4 min with monthly 1 d
gaps and, with probability 0.2, one quarter in four lost; white noise plus AR(1) red noise (time scale 0.2-2 d,
amplitude 0-0.3 of the white); period log-uniform 200-730 d; duration from a solar-like star times U(0.4, 1.0);
trapezoid transits; sinusoidal timing variation up to 0.1 d (`stress`: 0.1-0.3 d, reported, no bar);
**per-event SNR uniform 3-5** against the realised box-mean noise.

Events are measured as a search would: best box SNR in a window of half-width 0.5 x duration + 0.1 d around the
linear ephemeris; selected at SNR >= 3. Transits with data that miss selection stay in the flux (genuinely missed
detectable events). With probability 0.3 (when >= 3 are selected) one selected event is withheld at random and also
stays in the flux. The duration given to the engines is the true one times U(0.8, 1.2). The depth prior is therefore
biased deep near threshold, as in real use.

### 3.2 Real-noise stratum (to build before the look)
At least 250 evaluation systems planted with the same generator on real Kepler light curves of non-host, non-KOI
stars never used in development of the alias engine, and CAL-V planted planets at MES 7-12 with their search-selected
events. Its definition and star list are frozen here, with hashes, before the look.

## 4. The look
One look. Systems are taken in index order from `eval` index 1 until 500 evaluable systems (>= 2 selected events)
are collected in the synthetic stratum, capped at 1,000 generated; plus the real-noise stratum. Output must be named
`eval-look*.json` (the code refuses the `eval` split otherwise).

*Disclosure:* eval index 0 was generated once on 2026-12-13 inside a mutation test of that guard (the guard was
disabled to confirm the test fails). Its output went to a pytest temporary file that was deleted unread. Index 0 is
excluded from the look; that is why the look starts at index 1.

## 5. Pass rule (whole system per decision, both strata pooled and also reported apart)
1. **True-period retention:** at most **one** evaluable system in which the true period is lost (not enumerated
   within 1%, or enumerated and disfavoured). 1/500 gives a 95% upper limit of 0.95%.
2. **Wrong-alias elimination (frozen by Captain's Ruling [CW-CR-005](CW-CR-005.md) Q12, 2026-12-13):**
   - **Pooled bar:** disfavour **≥ 50%** of testable wrong aliases across the synthetic (`≥ 500` evaluable) and real-noise (`≥ 250` evaluable) strata combined.
   - **Per-stratum floor (anti-masking guard):** disfavour **≥ 40%** of testable wrong aliases in **each stratum separately**.
   - **Engine-independent denominator (anti-gaming guard):** a testable wrong alias (≥ 1 covered predicted epoch) is defined strictly by the evaluation harness's physical data-coverage rule (e.g., ≥ 50% of in-transit cadences present), never by the candidate engine's internal coverage mask.
   (For scale only: on the development split v2 disfavours 85% and v1 97%.)

## 6. Reported, no bar (CW-CR-001)
For both engines, paired on the same systems: true-period retention, wrong-alias rejection, correct unique period,
incorrect unique period, unresolved multiplicity; each by per-event SNR (3-3.5-4-4.5-5), number of selected events,
coverage (lost module or not), red-noise amplitude and timing-variation amplitude; and losses split into
enumeration and evidence. Then (after a pass) TESS coverage of each surviving ephemeris for 5 planted planets.

## 7. Development check (dev split, 2026-12-13; [report](../reports/HOSTS-05/index.md))
300 dev systems, 251 evaluable: true period lost by **v2 in 8 (3.2%, 95% 1.4-6.2%)** and by **v1 in 59 (23.5%)**.
The gate allows about 0.2%. Two mechanisms in v2's 8: (a) 5 are gap edges, where the true transit fell in a data gap
and boxes shifted within the timing window onto flat data read as "absent"; (b) 3 are the selection-biased depth
prior (predicted epochs expected at SNR 6-8 against a true 3.5-4), so a real but ordinary dip counted against. v2 is
not taken to the look.
