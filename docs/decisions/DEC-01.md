+++
area = "pipeline"
becomes = "product.1"
date = "2026-12-09"
evidence = ["AGENTS.md", "README.md", "SETUP-01", "base:d82fe178b947c825154c057d938c9e20a24ee377"]
id = "DEC-01"
revised_at = "2026-12-09T05:50:45.577480111Z"
scope = ["src/", "requirements.txt"]
status = "accepted"
superseded_by = []
supersedes = []
title = "Use established peer-reviewed open-source astrophysics libraries only"

[author]
agent = "agent-3367709"
person = "junovhs"
+++

# DEC-01: Use established peer-reviewed open-source astrophysics libraries only

## Context

ColdWorlds aims to publish a credible, completeness-calibrated census of long-period cold giants across Kepler, K2, TESS, and Gaia DR4. Unproven black-box detectors undermine scientific reproducibility and make false-alarm calibration unreliable.

## Decision

Use established, peer-reviewed open-source astrophysics libraries only (`lightkurve`, `wotan`, `transitleastsquares`, `triceratops`, ESA Gaia DR4 TAP, NASA Exoplanet Archive TAP). No black-box custom detectors may be deployed without passing the frozen injection-recovery gate.

## Why

Peer-reviewed transit search and vetting tools have well-understood statistical behavior, published systematics, and community trust, letting us focus compute on uniform multi-mission coverage and Gaia DR4 mass constraints.

## Alternatives rejected

Building a custom neural-network or black-box anomaly detector from scratch: rejected because it is harder to calibrate, lacks peer-reviewed false-positive priors, and risks overfitting to Kepler/TESS systematics without a strict injection-recovery proof.

## Consequences

All detection, detrending, vetting, and catalog crossmatch code stays inspectable, reproducible, and defensible to astronomers. Any future custom detector must be benchmarked as a versioned v2 upgrade against the frozen injection-recovery gate.
