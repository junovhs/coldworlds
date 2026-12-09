+++
area = "operations"
becomes = "product.3"
date = "2026-12-09"
evidence = ["AGENTS.md", "SETUP-01", "base:d82fe178b947c825154c057d938c9e20a24ee377", "src/stream_check.py"]
id = "DEC-03"
revised_at = "2026-12-09T05:50:45.766966721Z"
scope = ["src/stream_check.py", "src/", "shards/"]
status = "accepted"
superseded_by = []
supersedes = []
title = "Disk-lean AWS Open Data streaming on Homebox with post-shard FITS purge"

[author]
agent = "agent-3367709"
person = "junovhs"
+++

# DEC-03: Disk-lean AWS Open Data streaming on Homebox with post-shard FITS purge

## Context

Homebox runs bounded hourly shards across hundreds of thousands of Kepler, K2, and TESS stars. Retaining raw FITS files permanently would quickly exhaust local disk space.

## Decision

Stream light curves directly from AWS Open Data (`s3://stpubdata/...`, `--no-sign-request`) or MAST, emit compact JSON/Parquet shard receipts + candidate diagnostic plots, and purge all raw FITS files after each shard.

## Why

Zero-bloat streaming verified <1s latency on AWS Open Data in Phase 0 and lets Homebox grind 200+ shards unattended without ever filling its disk.

## Alternatives rejected

Downloading and caching full Kepler/K2/TESS FITS archives locally on Homebox: rejected because raw FITS across all missions requires terabytes of storage and creates operational maintenance overhead when NASA/AWS already hosts them immutably.

## Consequences

Homebox storage stays tiny and predictable; re-running any star simply re-streams from AWS Open Data/MAST, while SHA-256 receipts and diagnostic plots remain permanently reproducible in git/artifacts.
