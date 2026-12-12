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


def test_frozen_fp_batch_is_fresh_false_positive_hosts_only():
    import csv
    from src.fresh_pool import FP_KOI_CSV, FP_OUT
    d = json.loads(Path(FP_OUT).read_text())
    hosts = d["hosts"]
    assert len(hosts) == len(set(hosts)) == d["size"] == 400
    rows = list(csv.DictReader(open(FP_KOI_CSV)))
    fp = {int(r["kepid"]) for r in rows if r["koi_disposition"] == "FALSE POSITIVE"}
    conf = {int(r["kepid"]) for r in rows if r["koi_disposition"] == "CONFIRMED"}
    assert set(hosts) <= fp and not set(hosts) & conf
    from src.fresh_pool import PRIOR_LISTS, ids_in
    for lst in PRIOR_LISTS:                       # every earlier list except the all-KOI id list itself
        if not lst.endswith("koi-ids.csv.gz"):
            assert not set(hosts) & ids_in(lst), lst
    assert not set(hosts) & set(json.loads(Path(OUT).read_text())["pool"])
    for p, sha in {**d["koi_csv"], **d["prior_lists"], **d["fresh_pool"]}.items():
        assert _sha(p) == sha
