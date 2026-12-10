"""Inventory TESS SPOC sectors from MAST metadata and verify keys on stpubdata."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path

from astroquery.mast import Observations
from numpy.ma import is_masked

from src.tess_stream import lightcurve_keys


def inventory(tics):
    tics = sorted(set(tics))
    Observations.TIMEOUT = 30
    rows = Observations.query_criteria(
        obs_collection="TESS", dataproduct_type="timeseries",
        provenance_name="SPOC", target_name=[str(tic) for tic in tics],
    )
    pairs = sorted({
        (int(row["target_name"]), int(row["sequence_number"]))
        for row in rows if not is_masked(row["sequence_number"])
    })
    output = {tic: [] for tic in tics}
    with ThreadPoolExecutor(max_workers=4) as workers:
        for (tic, sector), keys in zip(pairs, workers.map(lambda p: lightcurve_keys(*p), pairs)):
            output[tic].append({"sector": sector, "keys": keys})
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("targets", type=Path)
    rows = json.loads(parser.parse_args().targets.read_text())["targets"]
    print(json.dumps(inventory(t["archive_id"] for t in rows if t["mission"] == "TESS"), indent=2))
