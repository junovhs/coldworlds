import pytest

from scripts.audit_p1_cal import quarters


def test_distinct_data_quarters_not_segment_count():
    def seg(timestamp, cadences=3):
        return {"key": f"kplr000002345-{timestamp}_llc.fits", "cadences": cadences}
    first = seg("2009131105131")
    assert quarters({"archive_id": 2345, "segments":
                     [first, first.copy(), seg("2009166043257", 0), seg("2013131215648"), seg("2010009091648"), seg("2010078095331")]}) == [0, 4, 17]
    with pytest.raises(ValueError, match="Unidentified"):
        quarters({"archive_id": 2345, "segments": [seg("2020131105131")]})
    with pytest.raises(ValueError, match="Unidentified"):
        quarters({"archive_id": 3456, "segments": [first]})
