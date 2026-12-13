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

**Not in v0** (listed in each dossier's missing evidence): an alternative extraction and a joint transit fit; TESS coverage (HOSTS-05); the detector-coincidence test (VET-27); the blind second review packet; known-planet ephemerides as extra hypotheses (HOSTS-10).
