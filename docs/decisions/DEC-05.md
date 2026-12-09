+++
area = "product"
becomes = "product.5"
date = "2026-12-09"
evidence = ["AGENTS.md", "SETUP-01", "base:d82fe178b947c825154c057d938c9e20a24ee377", "predictions/active.json"]
id = "DEC-05"
revised_at = "2026-12-09T05:50:45.981143615Z"
scope = ["predictions/", "docs/index.html"]
status = "accepted"
superseded_by = []
supersedes = []
title = "Public git-timestamped next-transit predictions and owner-gated external releases"

[author]
agent = "agent-3367709"
person = "junovhs"
+++

# DEC-05: Public git-timestamped next-transit predictions and owner-gated external releases

## Context

Long-period single-transit and duotransit candidates are notoriously susceptible to period aliases and false positives; true scientific proof comes from blind next-transit predictions verified by future observations.

## Decision

Record every vetted candidate's next-transit window in git-timestamped `predictions/active.json`, score due windows automatically into `predictions/scoreboard.json` (`Hit`, `Alias Ruled Out`, `Pending`) as new TESS sectors drop, and forbid external announcements or catalog submissions without explicit owner approval.

## Why

Self-verifying predictions provide an indisputable, objective scoreboard for ColdWorlds' accuracy, and owner-gating external release prevents unvetted candidates from ever being announced prematurely.

## Alternatives rejected

Keeping predictions private until a paper is drafted: rejected because public git timestamps prove blind predictive power before new TESS sectors arrive. Allowing autonomous agents to post or submit candidates externally: rejected because premature claims of unconfirmed planets damage scientific credibility.

## Consequences

Every vetted candidate gets a falsifiable, timestamped prediction scored automatically as TESS observes again, while external announcements and submissions remain strictly owner-gated.
