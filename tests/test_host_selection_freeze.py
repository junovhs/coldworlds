import hashlib
import json
from pathlib import Path

from src.host_selection import SEED, canonical, select


def test_frozen_500_host_selection_reproduces_byte_identically():
    inp_raw = Path("docs/reports/HOSTS-500/selection-inputs.json").read_bytes()
    frozen_raw = Path("docs/reports/HOSTS-500/selection-frozen.json").read_bytes()
    data = json.loads(inp_raw)
    feats = {int(k): v for k, v in data["features"].items()}
    res = select(data["parent_ids"], data["exclusions"], feats, SEED)
    res["inputs_sha256"] = hashlib.sha256(inp_raw).hexdigest()
    assert canonical(res).encode() == frozen_raw
    assert res["counts"] == {"parent": 3521, "rejected": 243, "eligible": 3278,
                             "ranked": 400, "random": 100, "shortfall": 0}
    assert len(res["blocks"]) == 6
    assert [len(b["order"]) for b in res["blocks"]] == [50, 100, 100, 100, 100, 50]
