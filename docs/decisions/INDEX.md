# Decision index

Decisions record registered rules; run receipts record results. Strategy and roles: **[CW-EO-001](../orders/CW-EO-001.md)** (founding strategic directive, adopted 2026-12-13; it governs conflicting strategy and role descriptions, owner directives prevail, and registered experiments keep their original rules, §10.3). Decisions before DEC-31 were written when Claude held the captain role; under CW-EO-001 §2.5 their sign-off references now transfer to the Project Captain.

| Decision | Title | Status | Date |
|---|---|---|---|
| [DEC-01](DEC-01.md) | Use established peer-reviewed open-source astrophysics libraries only | accepted | 2026-12-09 |
| [DEC-02](DEC-02.md) | Enforce Week-1 Go/No-Go gate and freeze v1 detector hyperparameters before Phase 2 | accepted | 2026-12-09 |
| [DEC-03](DEC-03.md) | Disk-lean AWS Open Data streaming on Homebox with post-shard FITS purge | accepted | 2026-12-09 |
| [DEC-04](DEC-04.md) | Monotonic hourly progress, single-star quarantine, and 2-failure circuit breaker | accepted | 2026-12-09 |
| [DEC-05](DEC-05.md) | Public git-timestamped next-transit predictions and owner-gated external releases | accepted | 2026-12-09 |
| [DEC-06](DEC-06.md) | Follow the Rule of Least Power and Reuse-Before-Build | accepted | 2026-12-09 |
| [DEC-07](DEC-07.md) | Rewrite Phase 1 around where new long-period candidates are likely, not 10,000 random Kepler stars | accepted | 2026-12-10 |
| [DEC-08](DEC-08.md) | Gate every run by its measured duration; long runs need a plan, a pilot, reviews and sign-off | accepted | 2026-12-10 |
| [DEC-09](DEC-09.md) | Run ColdWorlds with three roles: the Dot grinds, Claude captains, Claude Science vets big initiatives | accepted | 2026-12-10 |
| [DEC-10](DEC-10.md) | Score the control bench only after sealed, ID-only searches, and log every look | accepted | 2026-12-10 |
| [DEC-11](DEC-11.md) | Host the dashboard on a Cloudflare Worker at coldworlds.strangesystems.dev, deployed only from origin/main | accepted | 2026-12-10 |
| [DEC-12](DEC-12.md) | The public site is a science-communication front built from the project's records; announcements only as numbered circulars | accepted | 2026-12-10 |
| [DEC-13](DEC-13.md) | The owner's design reference (site/art/reference.webp) is the canonical look of the public site | accepted | 2026-12-10 |
| [DEC-14](DEC-14.md) | Periodic detections need SDE >= 12 and at least 3 transits that each carry their share of the signal | accepted | 2026-12-10 |
| [DEC-15](DEC-15.md) | Phase 1 false-alarm standard: expected false alarms surviving vetting, from two nulls, by period and transit count | accepted | 2026-12-10 |
| [DEC-16](DEC-16.md) | Recovering one crashed null-run record, and which first-pass differences block a score | accepted | 2026-12-11 |
| [DEC-17](DEC-17.md) | Ready to grind means measured checklist R1-R10, not 3 new candidates | accepted | 2026-12-11 |
| [DEC-18](DEC-18.md) | R2 completeness is measured against duration-scale SNR (MES), not the injection's white-noise target SNR | accepted | 2026-12-11 |
| [DEC-19](DEC-19.md) | CAL-V stays paused until a tuned vetting combination passes criterion 3 on held-out stars | accepted | 2026-12-11 |
| [DEC-20](DEC-20.md) | Vetting v1 rule 1 is frozen from the CAL-V slice's tune side before the held-out half is read | accepted | 2026-12-11 |
| [DEC-21](DEC-21.md) | Physical vetoes sit outside Science's 5-threshold limit | accepted | 2026-12-11 |
| [DEC-22](DEC-22.md) | R5 is scored on an evaluation-only batch of fresh false-positive hosts, frozen before results | accepted | 2026-12-12 |
| [DEC-23](DEC-23.md) | R4 restated as per-list purity on the 95% upper limit; planet hosts first with host-derived sequential nulls; thresholds set at fixed planted-planet loss | accepted | 2026-12-12 |
| [DEC-24](DEC-24.md) | Owner accepts a main candidate list of about 10 that may be two-thirds false (purity bar stays 1/3) | accepted | 2026-12-12 |
| [DEC-25](DEC-25.md) | Hosts route after VET-19: N_good >= 4 main list, mirrored-astrophysics null accounting, unsealed host pilot first, CAL-16 fails at the second survivor | accepted | 2026-12-12 |
| [DEC-26](DEC-26.md) | The known-planet mask as built (cadence removal at 2x duration) is not adopted for v1 | accepted | 2026-12-12 |
| [DEC-27](DEC-27.md) | Detrending window v2: period-routed 1.5 d / 3.0 d search (RT) preferred over plain 1.5 d (W15), judged by pre-registered Gates A-C | accepted | 2026-12-12 |
| [DEC-28](DEC-28.md) | CAL-16's two-chance stopping rule is void (7.6% at the boundary); host-consuming null runs held until a host-dependence-aware redesign; 300-730 d recovery is a primary metric; first milestone is one substantiated long-period planet | accepted | 2026-12-12 |
| [DEC-29](DEC-29.md) | Host discovery programme runs under an individual evidence protocol; R4 stays for catalogue claims; sealed null test redesigned (host unit, zero-survivor endpoint); pilot moves to matched non-hosts; long-period track approved | accepted | 2026-12-12 |
| [DEC-30](DEC-30.md) | R4 noise budget frozen as U <= (2Y - A)/3521; at the low planning yield the host-unit sealed test cannot demonstrate R4, so CAL-16 is deferred and the host search runs in the discovery-search release state | accepted | 2026-12-12 |
| [DEC-31](DEC-31.md) | Adopt CW-EO-001 as the founding strategic directive; ChatGPT Project Captain, Claude Execution Lead | accepted | 2026-12-13 |
| [DEC-32](DEC-32.md) | Captain's Ruling CW-CR-001 is the controlling interpretation (Q1-Q7) | accepted | 2026-12-13 |
| [DEC-33](DEC-33.md) | 500-host selection method v1 (commit 42ed456) approved by the Captain (CW-CR-002) with frozen weights 35/30/20/15 and the committed seed; execute once after metadata, L5 and GATE-20 are frozen; audit flags go to review, never to replacements or reweighting | accepted | 2026-12-13 |
| [DEC-34](DEC-34.md) | DEC-27 Gate B2 passed on the tune half (main-list noise 0, low 9, planted main 207 vs 159); vetting rule RT-1 (dur 0.35, edge 0.67, late 18) frozen before the held-out half is read | accepted | 2026-12-13 |
