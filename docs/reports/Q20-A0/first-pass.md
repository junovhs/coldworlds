# Q20 Stage A0: first catalogue and literature checks

**Status: partial.** No prior report of either fixed event was found in the checked records. This is not verified novelty, source attribution, a candidate claim, or clearance to open archival photometry.

Authority: [CW-CR-013](../../orders/CW-CR-013.md). [Frozen A0 protocol](catalogue-freeze-v1.json) SHA-256 `333583d713a190757652430aa1520bb149ce8bb9e1391cc1b6c2472ce0cc9ff4`, on `main` at `c7a7d8a73a804c820e5784fb61e13d7b253d4188` before querying. [Machine-readable receipt](catalogue-receipt.json) contains exact query strings, source URLs, response hashes, ephemerides, and screening results. No FITS, pixels, flux, or reserved intervals were accessed.

| KIC | DR25 KOI and TCE checked | Event-time comparison | Kirk EB table |
|---|---|---|---|
| 7757620 | No exact KIC row returned in either table | Unresolved: the pilot identifies K05422.01; supplemental catalogue identity and timing require a separate logged check | No exact KIC row |
| 9286088 | K04318.01 and TCE 1 | Neither fixed event overlaps. KOI residuals +1.7837985 d and −4.9602650 d against tolerances 0.1819585 d and 0.2143198 d. TCE gives the same disposition. | No exact KIC row |
| 9450647 | K00110.01 and TCE 1 | Neither fixed event overlaps. KOI residuals −4.7763285 d and −4.7482968 d against tolerances 0.0843816 d and 0.0850100 d. TCE gives the same disposition. | No exact KIC row |

## Literature checked

On 2026-12-14 UTC, downloaded the primary arXiv PDFs and searched extracted full text including embedded printed tables for exact KICs 7757620, 9286088, 9450647 and KOI variants K05422/5422, K04318/4318, K00110/110 with KOI context. Found no matching identity in the checked texts or printed tables. This is not a claim about unpublished search inputs or a complete negative for missing machine-readable tables or unverified aliases.

| Primary source | Material checked | PDF SHA-256 |
|---|---|---|
| [Wang et al., 2015 preprint](https://arxiv.org/abs/1512.02559), resolved from Uehara’s reference | Text and printed KIC/KOI event tables | `282fb1d83993dea31aca2db4da2227953dc04ac3e67db6e609ce59b550d5bd6f` |
| [Uehara et al. 2016](https://arxiv.org/abs/1602.07848) | Text and printed KOI epoch tables | `f8a463eb65265139c859735ed5f252c213df15872a9c2af0e2688ad71aec70f6` |
| [Foreman-Mackey et al. 2016](https://arxiv.org/abs/1607.08237) | Text and KIC/epoch candidate and rejected-signal tables | `1a8f53e264cd981550328036b0c279938f09f52d9ed227e2272b7493888c1a29` |
| [Kawahara & Masuda 2019](https://arxiv.org/abs/1904.04980), the KM entry identified by Q20 | Text and printed KeLP catalogue tables | `fd9c92677684cb5a0af1884a9c8b871c70e522fee36b09536978a8021ba63e91` |
| [Hansen & Dittmann 2026](https://arxiv.org/abs/2608.23425) | Text and reported KIC IDs; no inference from the broader target roster | `029c4e177498d30931d11f19d7b4fa5495ee92ccefa007f8ff107e7b031f03fb` |

The order’s alternate “Kipping & Mathur+19” wording was not resolved to a distinct primary event catalogue. This report does not silently treat those authors as the same citation. No result depends on assuming that this reference or a missing entry clears a target. No case was eliminated at this step.

Next: run only the separately frozen supplemental exact-identity queries to resolve the known-host discrepancy and to check any alternate names in the same papers. A1 is not authorized to start until the separately tested on-main freeze and the required live publication path are verified.
