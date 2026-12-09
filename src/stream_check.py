"""Zero-bloat AWS Open Data (stpubdata) Kepler & TESS streaming verifier."""

from __future__ import annotations

import xml.etree.ElementTree as ET
import requests

S3_BASE = "https://stpubdata.s3.amazonaws.com"
S3_NS = {"s3": "http://s3.amazonaws.com/doc/2006-03-01/"}


def list_open_data_keys(prefix: str, max_keys: int = 5, timeout: int = 20) -> list[dict[str, object]]:
    """List public Kepler/TESS FITS keys directly from AWS Open Data S3 (no credentials, no disk bloat)."""
    resp = requests.get(
        S3_BASE,
        params={"list-type": "2", "prefix": prefix, "max-keys": str(max_keys)},
        headers={"User-Agent": "ColdWorlds/0.1"},
        timeout=timeout,
    )
    resp.raise_for_status()
    root = ET.fromstring(resp.text)
    out = []
    for item in root.findall("s3:Contents", S3_NS):
        key = item.findtext("s3:Key", default="", namespaces=S3_NS)
        size = int(item.findtext("s3:Size", default="0", namespaces=S3_NS))
        out.append({"key": key, "size_bytes": size})
    return out


if __name__ == "__main__":
    for label, prefix in [
        ("Kepler Q1-Q17 lightcurves (KIC 008873090 / Kepler-421)", "kepler/public/lightcurves/0088/008873090/"),
        ("TESS SPOC Sector 1 lightcurves", "tess/public/tid/s0001/0000/0000/"),
    ]:
        keys = list_open_data_keys(prefix, max_keys=5)
        print(f"{label}: {len(keys)} keys; sample={keys[0] if keys else 'none'}")
