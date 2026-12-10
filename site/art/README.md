# Site art

- `reference.webp`: the owner's canonical design reference for the public site (2026-12-10). New pages and changes follow its look: paper, black ink, yellow/blue/red spot colours, heavy serif headlines, mono labels, engraved illustrations. Its numbers and labels are placeholders: the site shows only real records, never invented IDs, serials or stamps.
- `make_art.py`: draws the engraved SVG illustrations and Fig. 1 into `src/assets/` (stdlib only). Run `python3 site/art/make_art.py`.
- `ink_strokes.py`: draws the hand-inked underlines by stamping the owner's licensed Tiptop "Master Ink" brush tip along a path. The brush itself stays in the owner's Dropbox; only the marks are committed. Needs numpy + Pillow (`.ishoo/venv-pipe01`).
- `src/assets/ink/*.webp` (fine-grain, dry-ink, roller-streaks): the owner's procedural ink masks, converted to WebP. Used on rules, outlines, chips and the yellow offset block; never on body text.
