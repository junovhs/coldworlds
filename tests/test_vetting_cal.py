import gzip

import pytest

from src.vetting_cal import sha, verified_inputs


def test_fail_closed_on_any_unsealed_vetting_input():
    raw = b'{"archive_id": 1234}'
    bundle = gzip.compress(raw+b"\n")
    pool = {"bundle_sha256": sha(bundle), "selected_stars": 1, "records": [
        {"kic": 1234, "quarters": 8, "meets_eight_quarters": True,
         "peaks": [{"iteration": 0, "period_days": 99.5}]}]}
    seal = {"bundle_sha256": sha(bundle), "receipts": {"1234.json": sha(raw)}}
    assert verified_inputs(pool, seal, bundle) == ([raw], {(1234, 0): (99.5, sha(raw))})
    with pytest.raises(ValueError, match="compressed bundle"):
        verified_inputs(pool, seal, gzip.compress(b"{}"))
    seal["receipts"]["1234.json"] = sha(b"{}")
    with pytest.raises(ValueError, match="Receipt hash"):
        verified_inputs(pool, seal, bundle)
    pool["records"][0]["quarters"] = 7
    with pytest.raises(ValueError, match="eight-quarter"):
        verified_inputs(pool, seal, bundle)
