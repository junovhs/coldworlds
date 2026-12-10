# MonoTools compatibility check

Scheduled checkpoint: 2026-12-09 17:00 UTC. The separate Python 3.10 environment installed MonoTools 1.0.0 with its declared dependency versions and passed `pip check`. The working Kepler/TESS stream environment was not changed.

The first `from MonoTools import search` failed because celerite2 imports pkg_resources. Installing setuptools 80.10.2 in the separate environment moved the failure to MonoTools/search.py:74, where the release imports `starpars`, which is absent from the wheel. The official pymc branch at a4177b08d4d1e3587a657cf54360415cd8f40642 also did not list that module. Check for a supported independent fitting entry point or known-working upstream revision before considering any compatibility change. No detector code was altered and no transit search was claimed.

## 18:00 UTC follow-up

Removing the unused `starpars` import in the isolated environment allowed `from MonoTools.search import target` to succeed; no search logic was modified. Original search.py SHA-256: `e6f062199ecc422b040c1a6b2d81d6f931d6e687011828494097949ee7ae2b34`; import-only patch: `17d9cd5479f971b94615726ed70f5a0775abf232348471ec2d0249e3574cf0f8`.

MonoTools uses the pandas 1.x append API. The initial pandas downgrade conflicted with the installed xarray and ArviZ; the isolated combination pandas 1.5.3, xarray 2023.12.0 and ArviZ 0.18.0 passed pip check. The manual synthetic Batman test `OPENBLAS_NUM_THREADS=1 python tests/monotools_smoke.py` then reached the search: it stopped at a missing `target.get_interpmodels` method before evaluating a candidate. The bundled legacy module has a function with that name but cannot import under this stack (missing pymc3_ext); its signature is also different. Do not splice the implementations together or count this as a recovery. Test a supported upstream revision or another owner-approved established package before scheduling a full control run.

## 19:00 UTC follow-up

The upstream December 2022 revision `d5e82c685b19122fe791579e70317aa494d634ec` contains both `MonoTools/starpars.py` and the class method `get_interpmodels`. Current `pymc` and `old_pymc3` branch heads have the call but not the class method. The archived revision pins Python-package versions from the older PyMC3 stack; began a fresh isolated Python 3.10 pip dependency dry run, not an install or a claim of compatibility. Re-run the synthetic smoke before considering it for a science run.

Separately, verified the SHA-256 of the frozen benchmark against the mapping receipt and generated `blind-search-inputs.json` with 16 unique mission/archive ID pairs (eight each). The search input omits even the answer-key row indices. Its SHA-256 is `163778c44d2035ad44154ecad8b773202f315c5e2f9dc8e707cdf9843521fdaa`. The search should receive only this file; scoring must happen after the search output has been saved and hashed. No controls scored.

## 20:00 UTC follow-up

The older upstream revision's dependency dry run did not resolve within its time limit. Inspected package metadata: archived MonoTools pins PyMC3 3.8, while pymc3-ext releases 0.1.0 and 0.1.1 require PyMC3 3.9 or newer. Exoplanet 0.5.3 also requires PyMC3 3.9 or newer and NumPy below 1.22, in conflict with the archived revision's NumPy 1.22 pin. This explains why a straightforward legacy install cannot be assumed; no supported older runtime was verified.
