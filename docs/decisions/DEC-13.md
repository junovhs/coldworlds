+++
area = "product"
becomes = "history"
date = "2026-12-10"
evidence = ["SITE-05", "base:becbe74e217783b6bd02de5d79fcab16073f5379"]
id = "DEC-13"
revised_at = "2026-12-10T05:16:21.637337359Z"
scope = ["site/", "docs/"]
status = "accepted"
superseded_by = []
supersedes = []
title = "The owner's design reference (site/art/reference.webp) is the canonical look of the public site"

[author]
agent = "agent-2795283"
person = "junovhs"
+++

# DEC-13: The owner's design reference (site/art/reference.webp) is the canonical look of the public site

## Context

Several design rounds (early-web professor page, paper/LaTeX, a newspaper-dispatch variant) left the look unsettled. On 2026-12-10 the owner supplied an illustrated paper reference and an alternative dispatch-style one, and asked the captain to choose.

## Decision

The illustrated paper reference is canonical and is committed at site/art/reference.webp. Paper, black ink, yellow/blue/red spot colours, heavy serif headlines (Fraunces), mono labels, engraved SVG illustrations, ink-masked rules and chips, brush-drawn underlines. Its placeholder numbers and labels are never copied: every figure on the site comes from records, and decoration never asserts a fact (no invented star IDs, serials, ISSNs or 'verified' stamps).

## Why

Its illustrations teach (transit, detection bar, pipeline) and its structure matches the site's sections, so the look serves reading. Credibility is the product, so decoration must not make claims.

## Alternatives rejected

The newspaper-dispatch reference (masthead, registration marks, barcode, ISSN, VERIFIED stamps): rejected because its props are invented credentials and it reorganises the page around the print metaphor. The plain professor-page draft: superseded by the owner's request for more designed, illustrated communication.

## Consequences

Changes to the site are compared against reference.webp. Illustrations are regenerated with site/art/make_art.py and ink_strokes.py rather than hand-edited.
