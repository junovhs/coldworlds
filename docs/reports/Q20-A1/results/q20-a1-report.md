# CW-CR-013 Stage A1 Three-Signal Elimination Report

- **Authority:** CW-CR-013 §§2–5
- **Freeze:** `docs\reports\Q20-A1\freeze-v1.json` (SHA-256 `150e25a5fe9e14788c2e2fbd4141417f50652acdb9b802d4eb66a55e65e9ffab`)
- **Run window:** `2026-12-14T23:03:47Z` → `2026-12-14T23:03:58Z` (10.33 s, `workers = 1`, `partial_cap_hit = False`)
- **Non-confirmatory notice:** All three cases were selected with knowledge of pilot outcomes; maximum admissible class is `investigated_signal` with `planet_candidate: false`.

## Summary

| KIC | Pair ID | Disposition | `planet_candidate` | Controls Passing | Stop Reason / Unresolved |
|---:|---|---|---|---:|---|
| 7757620 | `TB-TLS-7757620-p1` | **eliminated** | `False` | 0/8 | event1_forensics_failed:pdc_snr_below_min,sap_snr_below_min; duration_outside_physical_t14_circ_bounds |
| 9286088 | `TB-NUA-9286088-3-10` | **eliminated** | `False` | 0/8 | event2_forensics_failed:pdc_snr_below_min,sap_snr_below_min |
| 9450647 | `TB-TLS-9450647-p5` | **eliminated** | `False` | 0/8 | event1_forensics_failed:pdc_snr_below_min; duration_outside_physical_t14_circ_bounds |

## KIC 7757620 (`TB-TLS-7757620-p1`)
- **Disposition:** `eliminated` (`planet_candidate: false`; elapsed `3.14 s`)
- **Gaia DR4 30″ cone:** `resolved`, `17` sources, nearest neighbour `5.751987214925665`″ (G = `20.926348`).
- **Pair gates:** pass=`False`, fails=`['event1_forensics_failed:pdc_snr_below_min,sap_snr_below_min', 'duration_outside_physical_t14_circ_bounds']`, flags=`['vshape_preferred_on_at_least_one_event']`.
- **DIO aggregate:** `unresolved_fewer_than_3_quarters`.

## KIC 9286088 (`TB-NUA-9286088-3-10`)
- **Disposition:** `eliminated` (`planet_candidate: false`; elapsed `3.34 s`)
- **Gaia DR4 30″ cone:** `resolved`, `9` sources, nearest neighbour `4.4385630384346815`″ (G = `19.321348`).
- **Pair gates:** pass=`False`, fails=`['event2_forensics_failed:pdc_snr_below_min,sap_snr_below_min']`, flags=`['vshape_preferred_on_at_least_one_event', 'high_ingress_fraction']`.
- **DIO aggregate:** `unresolved_fewer_than_3_quarters`.

## KIC 9450647 (`TB-TLS-9450647-p5`)
- **Disposition:** `eliminated` (`planet_candidate: false`; elapsed `3.84 s`)
- **Gaia DR4 30″ cone:** `resolved`, `7` sources, nearest neighbour `11.97166588178843`″ (G = `17.470306`).
- **Pair gates:** pass=`False`, fails=`['event1_forensics_failed:pdc_snr_below_min', 'duration_outside_physical_t14_circ_bounds']`, flags=`['vshape_preferred_on_at_least_one_event']`.
- **DIO aggregate:** `unresolved_fewer_than_3_quarters`.
