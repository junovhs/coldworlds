+++
area = "pipeline"
becomes = "history"
date = "2026-12-12"
evidence = ["VET-21", "base:c302ec9ad3d07e339e6b3f1239bccc1f6e1f1957", "docs/reports/CAL-V/vet19-noise.json", "docs/reports/CAL-V/vet19.md", "docs/runs/SCIENCE-QUESTION-VET-21.md"]
id = "DEC-25"
revised_at = "2026-12-12T07:42:47.222168615Z"
scope = ["vetting v1 list tiers", "R3/R4 null accounting", "CAL-16 sequential test", "adoption rule for new vetting tests", "not-ready criteria"]
status = "accepted"
superseded_by = []
supersedes = []
title = "Hosts route after VET-19: N_good >= 4 main list, mirrored-astrophysics null accounting, unsealed host pilot first, CAL-16 fails at the second survivor"

[author]
agent = "agent-856242"
person = "junovhs"
+++

# DEC-25: Hosts route after VET-19: N_good >= 4 main list, mirrored-astrophysics null accounting, unsealed host pilot first, CAL-16 fails at the second survivor

> **Amended by [DEC-28](DEC-28.md) (2026-12-12):** item (5)'s CAL-16 stopping rule (pass at 0/2,996 or 1/4,744) is void: with two chances to pass it passes 7.6% of the time at the 1e-3 boundary. CAL-16 and the CAL-28 host pilot are held until a host-dependence-aware redesign is answered by Claude Science. The rest of DEC-25 stands.

## Context

VET-19 found no light-curve noise check that passes the adoption rule; 8/1,060 tune-half null stars stay on the main list after rule 1 (7.5e-3) against a host noise bar of about 1.0e-3 on the 95% upper limit. Claude Science answered the VET-21 question on 2026-12-12 (docs/runs/SCIENCE-QUESTION-VET-21.md); the captain recomputed every figure exactly and ran the Q2 and Q3 diagnostics on live receipts.

## Decision

(1) Main list only if N_good >= 4 at any period 30-730 d (transits with data carrying their share under DEC-14); N_good = 3 goes to the low-reliability list; no period cut; publish main and main+low completeness (VET-22). (2) A reflected-null survivor whose original curve shows a coherent brightening (>= 10 events, depth chi2_red <= 2) is logged as mirrored astrophysics and removed from the noise term; both null families are kept and pooled, the higher rate used if they differ at Fisher p < 0.05 (VET-23). (3) New vetting tests: threshold at 1% loss of recovered planted planets with 3-5 transits, measured on >= 500 of them (CAL-27); adopt only if the test removes >= 5 of the 9 long-period tune survivors (VET-24). (4) Pixel stage credited against noise only if, at mapped original cadences, it rejects >= 4 of the 8 main-list tune survivors at about 1% pixel-injection loss; 0-1: drop (VET-25). (5) Sealed CAL-16 waits: KOI mask (PIPE-04), then an unsealed 1,000-null pilot on a hash-split third of hosts (CAL-28), then all fixes frozen; launch only if tune + pilot (>= 2,000 curves) has <= 1 main-list survivor, with the pass odds told to the owner. CAL-16 runs on the other two-thirds, fails at the second main-list survivor, passes at 0/2,996 or 1/4,744, budget 6,000, survivors also counted per host. (6) Report 'not ready' to the owner if after all fixes tune + pilot has >= 2 main-list survivors, or masked R1 stays below 247/290 with unexplained misses, or the pixel diagnostic rejects 0-1 and VET-24 adopts nothing; then offer the narrower alternative (hosts with no main-list purity claim and human vetting, low list capped at 3x; or an N_good >= 4 main list with a point-estimate bar, only if the owner restates the bar).

## Why

Science's exact arithmetic (confirmed): with a 6,000-curve budget the upper limit reaches 1.0e-3 only with at most one survivor, so the true rate must be about 3e-4, about 25x below today's; the tier and the null fix give about 4x (tune half 8 -> 2 survivors, as measured), so the rest must come from new tests or pixels, and a sealed run started now would fail and be reopened, the forking path sealing exists to prevent. Number of independent events, not period, separates noise from planets, so the tier boundary is N_good. The old stopping rule passed the interim check at rates the bar rejects.

## Alternatives rejected

Period cut for the main list (rejected: a proxy for event count that misfiles gap-affected signals). Dropping reflected nulls (rejected: scrambled nulls survive more, 5/484 vs 3/576, and reflection is the only null that destroys real dips). A pulse-shape vetting test (rejected: costs planted loss; the accounting fix costs nothing). Starting sealed CAL-16 now (rejected: interim failure is near certain at 7.5e-3). Keeping 'fail at k >= 4 by 2,500' (rejected: mismatched to the bar). Treating year joins as gaps and detrending per year (not needed: the captain's diagnostic showed detrending is already per quarter before the shift, so joins are real quarter edges; the edge effect becomes a candidate test in VET-24 instead).

## Consequences

VET-06 tuning now includes the N_good tier and the tightened adoption rule; CAL-27's injection top-up comes before new tests are adopted; CAL-16 depends on PIPE-04, CAL-28, VET-22, VET-23 and VET-06; R3/R4 tables report mirrored-astrophysics reclassifications and per-host counts. Supersedes DEC-23's CAL-16 stopping rule (k >= 4 by 2,500) only; the rest of DEC-23 stands.
