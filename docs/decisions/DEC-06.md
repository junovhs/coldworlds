+++
area = "product"
becomes = "product.6"
date = "2026-12-09"
evidence = ["SETUP-02", "base:5304d1adb1b4ea9f5159d282b18abb7abd8371ad"]
id = "DEC-06"
revised_at = "2026-12-09T05:57:26.291163261Z"
scope = ["src/", "docs/", "shards/", "predictions/"]
status = "accepted"
superseded_by = []
supersedes = []
title = "Follow the Rule of Least Power and Reuse-Before-Build"

[author]
agent = "agent-3367709"
person = "junovhs"
+++

# DEC-06: Follow the Rule of Least Power and Reuse-Before-Build

## Context

AI agents can easily over-build custom pipelines, orchestrators, and dashboards when much simpler, already-built tools exist. The owner follows the Rule of Least Power: pick the least powerful tool that solves the job, and strongly prefer freely available, already-built software over reinventing it.

## Decision

Follow the Rule of Least Power and Reuse-Before-Build in strict order: (1) precomputed archive tables (`gaiadr4.nss_*`, NASA Exoplanet Archive), (2) freely available peer-reviewed libraries (`lightkurve`, `wotan`, `transitleastsquares`, `monotools`, `batman-package`, `triceratops`, `tess-point`, `epos`), (3) simple OS/GitHub/Ishoo primitives (`sha256sum`, flat JSON/TXT files, GitHub Actions, static HTML + matplotlib PNGs), and (4) thin custom glue code only where nothing existing fits.

## Why

Choosing the simplest proven tool minimizes bugs, keeps ColdWorlds auditable and easy for Dot to run hourly, and concentrates effort on real discoveries rather than plumbing.

## Alternatives rejected

Building bespoke detection, injection, orchestration, astrometric-fitting, and interactive-dashboard frameworks in-house: rejected because it adds maintenance burden, subtle scientific bugs, and delays real science when freely available, peer-reviewed tools and simple OS/GitHub primitives already solve the problem cleanly.

## Consequences

Agents write thin glue scripts (typically 40–100 lines) around established libraries and flat files instead of custom daemons or frameworks. Custom algorithms or services are built only when existing tools demonstrably fall short on a real requirement.
