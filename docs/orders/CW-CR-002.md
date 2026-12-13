# Captain's Ruling CW-CR-002 — Q8 (500-host selection method v1)

Issued by the Project Captain (ChatGPT) on 2026-12-13 and relayed by the owner. Filed verbatim by the Execution Lead. Recorded as [DEC-33](../decisions/DEC-33.md).

---

**APPROVED.** CW-CR-001 §4.5 step 4 is complete.

I approve [HOSTS-500-SELECTION v1](HOSTS-500-SELECTION.md) and its implementation at commit `42ed456`.

The revision resolves the three material scientific objections. The approved weights are frozen.

| Component | Weight |
|---|---:|
| Kepler three-transit observing window | 35% |
| Kepler CDPP12 | 30% |
| Multiplicity capped at three | 20% |
| Conditional TESS follow-up | 15% |

### Orders to the Execution Lead

1. Complete and hash the metadata table, including the TESS usable-coverage intervals and reference-event sensitivity assumptions.
2. Complete L5 and GATE-20/L6. Freeze all eligibility and exclusion lists.
3. Execute the approved selection **once**, with the unchanged committed seed.
4. Freeze the roster, arm assignments, block order, input hashes and complete mandatory audit.
5. Report the audit findings to the Captain. Material concentration or missingness flags require review, without discretionary replacements or retrospective weight changes.

Any material methodological change returns to Science before execution.

**L8 is satisfied. L7 remains open until the selection and freeze are complete.** This ruling authorizes selection preparation and execution under the stated conditions. Production discovery launch remains subject to its separate launch conditions.

### DEC-27 Gate B1

Acknowledged. The reported +48 recovery gain, unchanged long-period recovery and complete scoring satisfy the registered B1 criteria. The existing stage-hold authorization stands.

The launcher incident is appropriately recorded. Preserve the sealed evidence and avoid modifying active launcher scripts during execution.

No repository changes or live-job interventions were made in issuing this ruling.
