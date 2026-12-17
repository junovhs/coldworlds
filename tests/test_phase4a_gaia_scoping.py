"""Unit tests for Phase 4A Gaia DR4 Lane B single-query aggregation (GAIA-02)."""

from __future__ import annotations

from src.phase4a_gaia_scoping import LANE_B_SQL, aggregate_lane_b


def test_lane_b_sql_joins_on_source_id_not_solution_id():
    """nss_masses and nss_two_body_orbit carry distinct DPAC solution_ids; joining on solution_id returns 0 rows."""
    sql_lower = LANE_B_SQL.lower()
    assert "m.source_id=o.source_id" in sql_lower or "m.source_id = o.source_id" in sql_lower
    assert "solution_id=o.solution_id" not in sql_lower
    assert "solution_id = o.solution_id" not in sql_lower


def test_aggregate_lane_b_deduplicates_sources_and_applies_all_cuts():
    rows = [
        # Bright, nearby, <=13 Mj, m2_upper<=25 Mj, sig>=10, null fluxratio, outside aliases, has RVS, RUWE>1.4
        {
            "source_id": "1001",
            "m2": "0.010",
            "m2_upper": "0.015",
            "fluxratio": "",
            "period": "250.0",
            "significance": "15.0",
            "rv_n_good_obs_primary": "12",
            "solution_type": "AstroSpectroSB1",
            "phot_g_mean_mag": "10.5",
            "parallax": "12.0",
            "ruwe": "2.1",
        },
        # Duplicate row for same source_id 1001 (must count once in DISTINCT source_id metrics)
        {
            "source_id": "1001",
            "m2": "0.010",
            "m2_upper": "0.015",
            "fluxratio": "",
            "period": "250.0",
            "significance": "15.0",
            "rv_n_good_obs_primary": "12",
            "solution_type": "AstroSpectroSB1",
            "phot_g_mean_mag": "10.5",
            "parallax": "12.0",
            "ruwe": "2.1",
        },
        # Bright, nearby, 13-25 Mj, m2_upper > 25 Mj, inside 1-yr alias (365d), luminous fluxratio 0.05, clean RUWE 1.1
        {
            "source_id": "1002",
            "m2": "0.020",
            "m2_upper": "0.030",
            "fluxratio": "0.05",
            "period": "365.0",
            "significance": "7.5",
            "rv_n_good_obs_primary": "0",
            "solution_type": "Orbital",
            "phot_g_mean_mag": "11.8",
            "parallax": "6.0",
            "ruwe": "1.1",
        },
        # Faint/distant (G=14, parallax=2): counts in all_sky only, never in bright_nearby
        {
            "source_id": "1003",
            "m2": "0.008",
            "m2_upper": "0.010",
            "fluxratio": "0.0",
            "period": "500.0",
            "significance": "20.0",
            "rv_n_good_obs_primary": "5",
            "solution_type": "Orbital",
            "phot_g_mean_mag": "14.0",
            "parallax": "2.0",
            "ruwe": "",
        },
    ]
    counts, bright_sids = aggregate_lane_b(rows, dr3_count=1, multi_count=0)
    assert bright_sids == [1001, 1002]
    assert counts["all_sky_50_1000d_m2_le_25Mj"] == 3
    assert counts["bright_nearby_G12_d200_m2_le_25Mj"] == 2
    assert counts["bright_nearby_G12_d200_m2_le_13Mj"] == 1
    assert counts["bright_nearby_m2_upper_le_25Mj"] == 1
    assert counts["bright_nearby_sig_ge_10"] == 1
    assert counts["bright_nearby_fluxratio_le_0p01_or_null"] == 1
    assert counts["bright_nearby_outside_annual_aliases"] == 1
    assert counts["bright_nearby_with_rvs_epochs"] == 1
    assert counts["bright_nearby_ruwe_gt_1p4_or_null"] == 1
    assert counts["bright_nearby_also_in_dr3_nss"] == 1
    assert counts["bright_nearby_also_in_dr4_multiple_orbits"] == 0
    # Zero source_ids leaked into aggregate counts dict
    assert "1001" not in str(counts) and "1002" not in str(counts)
