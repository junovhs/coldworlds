+++
area = "product"
becomes = "history"
date = "2026-12-12"
evidence = ["GATE-13", "base:a3c8c1e96f21f9507c7f2b9675babd2b00a6ea33"]
id = "DEC-24"
revised_at = "2026-12-12T04:26:33.490332622Z"
scope = ["R4", "GATE-03", "DEC-23"]
status = "accepted"
superseded_by = []
supersedes = []
title = "Owner accepts a main candidate list of about 10 that may be two-thirds false (purity bar stays 1/3)"

[author]
agent = "agent-141487"
person = "junovhs"
+++

# DEC-24: Owner accepts a main candidate list of about 10 that may be two-thirds false (purity bar stays 1/3)

## Context

DEC-23 set R4 as main-list purity >= 1/3. Claude Science's W5 asked the owner to decide before the search whether follow-up can absorb a list of about 10 candidates (2-4 real expected among the 3,521 planet hosts) of which up to two-thirds may be false.

## Decision

The owner answered yes (2026-12-12). The R4 purity bar for the main list stays at 1/3, judged on the 95% upper limit as DEC-23 says. It is not tightened without the owner.

## Why

The owner's follow-up capacity is what sets how impure a list can be; Science asked for this to be settled before results, so the bar can't drift after candidates appear.

## Alternatives rejected

A smaller, purer list (for example purity 1/2), which would need a stricter threshold and fewer expected real finds.

## Consequences

GATE-03's R4 forecast uses purity 1/3. A change to the bar needs the owner and a new DEC.
