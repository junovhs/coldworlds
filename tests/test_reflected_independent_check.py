from pathlib import Path

from src.reflected_independent_check import audit


def test_independent_tally_matches_sealed_recovered_reflected_cohort():
    root = Path(__file__).resolve().parents[1]
    r = audit(root)
    assert r["full_receipts"] == 256 and r["first_pass_only"] == 64
    assert r["all_stars"]["stars_with_a_pass"] == 25
    assert r["all_stars"]["stars_searched"] == 320
    assert len(r["passing_peaks"]) == 26
    assert r["first_pass_passing_stars"] == 2
    assert r["near_year_peaks"] == 14
    assert [(x["transits_with_data"], x["stars_with_a_pass"]) for x in r["nonempty_strata"]] == [
        (3, 11), (4, 13), (5, 1),
    ]
