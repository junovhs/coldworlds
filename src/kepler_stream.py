"""Read public Kepler long-cadence quarters without a raw FITS cache."""

from __future__ import annotations

from lightkurve.io.kepler import read_kepler_lightcurve

from src.archive_stream import open_fits
from src.stream_check import list_open_data_keys


def long_cadence_keys(kic: int) -> list[str]:
    if not 1 <= kic <= 999_999_999:
        raise ValueError("Expected a positive KIC ID of at most nine digits")
    target = f"{kic:09d}"
    prefix = f"kepler/public/lightcurves/{target[:4]}/{target}/"
    rows = list_open_data_keys(prefix, max_keys=1000)
    if len(rows) == 1000:
        raise RuntimeError(f"Unsupported paginated listing for KIC {kic}")
    return sorted(row["key"] for row in rows if row["key"].endswith("_llc.fits"))


def read_quarter(key: str):
    """Read one pipeline PDCSAP quarter using Lightkurve's default quality mask."""
    if not key.startswith("kepler/public/lightcurves/") or not key.endswith("_llc.fits"):
        raise ValueError("Expected an AWS Kepler long-cadence light curve key")
    with open_fits(key) as buffer:
        return read_kepler_lightcurve(buffer).remove_nans()
