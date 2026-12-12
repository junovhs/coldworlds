from src.vetting_v1 import KEPLER_YEAR, edge_distance, features, phase_arc

SEGS = [{"t_start": 100.0, "t_end": 190.0, "gaps": [[140.0, 142.0]], "season": 1, "channel": 30},
        {"t_start": 195.0, "t_end": 285.0, "gaps": [], "season": 2, "channel": 44}]


def test_edge_distance_counts_gaps_and_product_edges():
    assert edge_distance(139.0, SEGS) == 1.0          # 1 d before an internal gap
    assert edge_distance(141.0, SEGS) == 0.0          # inside the gap
    assert edge_distance(192.0, SEGS) == 0.0          # between products
    assert edge_distance(240.0, SEGS) == 45.0         # middle of a product


def test_phase_arc_is_small_for_year_period_and_large_otherwise():
    assert phase_arc([200 + k * KEPLER_YEAR for k in range(4)]) < 1e-9
    assert phase_arc([200 + k * 500 for k in range(3)]) > 0.3


def test_features_from_receipt():
    peak = {"iteration": 2, "sde": 13.0, "period_days": 50.0,
            "windows": [{"epoch": 139.0, "cadences": 10}, {"epoch": 189.0, "cadences": 5},
                        {"epoch": 239.0, "cadences": 0}, {"epoch": 260.0, "cadences": 9}],
            "vetting": {"snr_per_transit": [9.0, 8.0, 0.0, 2.0]}}
    f = features({"segment_context": SEGS}, peak)
    assert f["pass_number"] == 3 and f["n_events"] == 3 and not f["in_year_zone"]
    assert f["edge_days"] == [1.0, 1.0, 25.0]
    assert f["frac_within_1.5d"] == 2 / 3 and f["frac_within_0.5d"] == 0
    assert f["n_seasons"] == 2 and f["channels"] == [30, 44]
    assert f["n_good"] == 2                       # DEC-25 count: 2 of 3 transits with data carry their share


def test_scrambled_events_map_back_to_original_time():
    from src.vetting_v1 import to_original_times
    # quarters 0-3 are year block 0, quarters 4-7 block 1; the two blocks swap places
    r = {"year_block_old_to_new": {"0": "1", "1": "0"}, "year_length_days": 100.0,
         "segment_context": [{"quarter": 1, "t_start": 0.0, "t_end": 90.0, "gaps": []},
                             {"quarter": 5, "t_start": 100.0, "t_end": 190.0, "gaps": []}]}
    assert to_original_times(r, [150.0, 40.0]) == [50.0, 140.0]
