# CW-EO-001 B.4 evidence: the external review script and reproductions of §6.1

| File | What | sha256 |
|---|---|---|
| [coldworlds_review.py](coldworlds_review.py) | The 2026-12-13 outside reviewer's read-only audit script, as received (read in full before running: repo files and NumPy only, no network, no writes) | `933fb008d35fbf6de60fb642510cc2eb4e27300bf3ca62414592d79e1412f7cd` |
| [reviewer-script-output.txt](reviewer-script-output.txt) | Its output, run from the repo root on 2026-12-13 about 00:05 UTC against the HOSTS-04 engine | n/a |
| [independent_reproduction.py](independent_reproduction.py) | The Execution Lead's own harness for the same design with independent seeds (20261213 + SNR), run against v1 and v2 | n/a |
| [independent-reproduction.json](independent-reproduction.json) | Its output | n/a |

**Engine revisions.** v1 is `src/alias_engine.py` at commit `f2214f7e` (HOSTS-04), sha256 `d581f13bb7bab41220be8b976f489efb9604f38038e6bc4706f3a9be163eb8be`. That is the file the reviewer's script reported, so they tested the same code. v2 is the HOSTS-06 revision (commit `d40cd9fa`).

**§6.1 result: independently reproduced (2026-12-13).** A 400 d planet with transits at 100, 500, 900 and 1,300 d; the first three are supplied as events and the fourth is left in the flux. True period disfavoured, out of 1,500 trials at each SNR:

| Engine | Harness | SNR 3 | SNR 4 | SNR 5 | Total |
|---|---|---|---|---|---|
| v1 | reviewer's script, seed 125 | 77 | 125 | 69 | **271 / 4,500** (6.0%) |
| v1 | own harness, independent seeds | 91 | 127 | 54 | **272 / 4,500** (6.0%) |
| v2 | own harness, independent seeds | 1 | 0 | 0 | **1 / 4,500** (0.02%) |
| v2 | reviewer's design via `python -m src.alias_engine withheld` (seed 125) | 5 | 1 | 1 | 7 / 4,500 (0.16%) |

Per the order this is a controlled failure example, not a production error estimate. v2's scores remain diagnostic until HOSTS-05's preregistered evaluation passes (§6.4).

*Caveat on independence:* the reproduction is the Execution Lead's own code. It is independent of the reviewer's script but not of the engine's author. The engine's author can't give it an independent sign-off (§2.2, §2.4).
