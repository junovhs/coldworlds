import pytest

from src.hosts_readiness import quarter_ids


def test_distinct_lc_quarters_with_q4_duplicate():
    kic = 11550481
    names = ["2010009091648_llc.fits", "2010078095331_llc.fits",
             "2010174085026_llc.fits", "2010270100000_slc.fits"]
    rows = [{"key": f"kplr{kic:09d}-{suffix}", "size_bytes": 5000} for suffix in names]
    assert quarter_ids(kic, rows) == [4, 5]


def test_unknown_lc_filename_fails_closed():
    with pytest.raises(ValueError, match="Unrecognized Kepler product"):
        quarter_ids(11550481, [{"key": "kplr011550481-2019999999999_llc.fits", "size_bytes": 1}])


def test_frozen_hosts_rebuild_from_preserved_inventory():
    from pathlib import Path
    import json
    from src.hosts_readiness import freeze

    reports = Path("docs/reports/P1-HOSTS-readiness")
    built = freeze(reports/"koi.csv.gz", reports/"coverage.json.gz",
                   Path("docs/reports/PIPE-01/control-targets.json"),
                   Path("controls/benchmark_v1.json"))
    snapshot = json.loads(Path("shards/P1-HOSTS-targets.json").read_text())
    assert built == snapshot
    assert built["launch_ready"] is False and "targets" not in built
    assert len(set(built["host_ids"])) == 3521
    assert (len(built["short_coverage_ids"]) +
            len(built["benchmark_exclusions_after_coverage"]) +
            len(built["hansen_dittmann"]["explicit_exclusions_after_coverage"]) +
            built["host_count"]) == built["catalogue_hosts"]
