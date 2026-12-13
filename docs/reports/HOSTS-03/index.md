# HOSTS-03: end-to-end dossier rehearsal (CW-EO-001 §3.3, A.2)

Code: [`src/dossier.py`](../../../src/dossier.py) (tests `tests/test_dossier.py`). One command per case: `python -m src.dossier KIND KIC --pixels`. It goes from the streamed Kepler photometry, through measured events (event archive), per-event consistency, binary and size checks, the difference-image offset, the catalogue match and the possible orbits (diagnostic only), to a classed disposition under CW-EO-001 §7.1. Development data only; each answer key is printed after the disposition and never feeds it.

| Case | Role (answer key) | Disposition | Strongest alternative |
|---|---|---|---|
| [KIC 3645438, 386 d](plain-3645438.md) | a planet: confirmed K04385.02 | **investigated signal**: already catalogued, so not new | none decisive; flags from two uncalibrated checks (below) |
| [KIC 8547972, 371 d](scramble-8547972.md) | a false alarm: year-scrambled null survivor | **search signal**: not a planet, noise | noise or a single excursion: 0 of 5 windows hold an individually measured dip |
| [KIC 8934235, 247 d](reflect-8934235.md) | an ambiguous case: reflected null on the main list | **investigated signal**: unresolved | flagged as binary and blend by uncalibrated checks; nothing calibrated decides it |

No case is called a planet candidate: that needs a blind second review, a checkable prediction and the owner's approval (§7.1, CW-CR-001 Q5).

**What the rehearsal caught (worth the Captain's attention).** The first run called the confirmed planet "not a planet: eclipsing binary", for two reasons:
- **A "secondary eclipse" at SNR 3.5 with 29% of the primary depth.** That's the largest of many trial phases in noise, and impossible for a 0.3 R_J planet.
- **A 5.1σ difference-image offset over only 3 quarters.** That check's cost on weak planets is unmeasured (VET-26).

Neither check has a frozen, calibrated threshold (VET-06, VET-26). The dossier now lets only calibrated or physical tests decide: the size bound (VET-15), the ≥ 3 individually measured events of §7.1, and the catalogue match. Uncalibrated checks raise a flag for review and never dismiss a signal (§3.3), and a catalogue match reads as "not new", not "not a planet". With that rule all three cases come out right.

The same rule has a cost: the ambiguous reflected null stays unresolved, though both flags point the right way. Calibrating the secondary-eclipse and pixel checks on weak planted planets (VET-06, VET-26) is what turns those flags into decisions.

**v1 upgrade (2026-12-13, L10/L12 met):** `src/dossier.py` v1 adds independent local linear detrending (`alt_detrend_check`), 5-point Kepler long-cadence-integrated joint trapezoid transit fits (`joint_trapezoid_fit`), explicit CW-EO-001 §7.1 rubric classes (`search signal` → `validated/confirmed`), and stripped blind second-reviewer packets (`.blind.json`, withholding answer key, disposition, kind, source receipt, and selection arm, with CW-CR-001 Q5's five reviewer fields).

### v1 Rehearsal: 5 Planted 3-Transit `≥ 300 d` Planets + 5 Tune-Half Null Survivors (`rehearsal-v1/`)

| Case | Period (d) | Class | Planet candidate? | Verdict | Alt detrend SNR | Joint fit depth (ppm) |
|---|---:|---|---|---|---|---:|
| `inject` KIC 1996492 | 568.2 | `investigated signal` | `False` | unresolved (uncalibrated flag) | 25.44 | 1199.1 |
| `inject` KIC 4048116 | 538.6 | `investigated signal` | `False` | unresolved (uncalibrated flag) | 30.12 | 584.8 |
| `inject` KIC 4173769 | 526.2 | `investigated signal` | `False` | unresolved (uncalibrated flag) | 11.69 | 607.7 |
| `inject` KIC 4588362 | 419.9 | `investigated signal` | `False` | unresolved (uncalibrated flag) | 27.51 | 1061.1 |
| `inject` KIC 4933698 | 678.3 | `investigated signal` | `False` | unresolved (uncalibrated flag) | 17.04 | 603.1 |
| `reflect` KIC 11072105 (p1) | 377.9 | `investigated signal` | `False` | not a planet: noise/single excursion | 15.29 | 131.6 |
| `reflect` KIC 9033300 (p2) | 398.4 | `investigated signal` | `False` | not a planet: noise/single excursion | 13.14 | 1078.1 |
| `scramble` KIC 5522802 (p1) | 348.8 | `investigated signal` | `False` | not a planet: noise/single excursion | 31.32 | 393.1 |
| `scramble` KIC 5808867 (p1) | 674.1 | `investigated signal` | `False` | unresolved (uncalibrated flag) | 11.83 | 443.8 |
| `scramble` KIC 7175289 (p1) | 622.5 | `search signal` | `False` | not a planet: noise/single excursion | 29.80 | 3107.1 |

All 5/5 null survivors stay strictly below `planet candidate` (4/5 immediately classified `not a planet`), and all 5/5 planted 3-transit planets survive with strong independent local-detrending SNR and trapezoid fits without being falsely dismissed. Every case emits a stripped `.blind.json` packet. Remaining downstream items (TESS coverage check, VET-27 detector coincidence) remain explicitly listed in each dossier's `missing_evidence`.
