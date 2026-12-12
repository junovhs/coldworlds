import json
from pathlib import Path

from src.fresh_pool import OUT, PRIOR_LISTS, _sha, excluded


def test_frozen_fresh_pool_is_disjoint_from_every_used_list_and_koi_eb_and_inputs_unchanged():
    d = json.loads(Path(OUT).read_text())
    pool = d["pool"]
    assert len(pool) == len(set(pool)) == d["size"]
    used, koi_eb = excluded()
    assert not set(pool) & used
    assert not set(pool) & koi_eb
    assert set(d["prior_lists"]) == set(PRIOR_LISTS)
    for p, sha in {**d["shards"], **d["prior_lists"]}.items():
        assert _sha(p) == sha, f"{p} changed after the pool was frozen"
