"""Read standard TESS SPOC light curves from stpubdata without a disk cache."""

from lightkurve.io.tess import read_tess_lightcurve

from src.archive_stream import open_fits
from src.stream_check import list_open_data_keys


def lightcurve_keys(tic: int, sector: int) -> list[str]:
    if not 1 <= tic < 10**16 or not 1 <= sector <= 9999:
        raise ValueError("Expected a positive TIC ID and sector")
    target = f"{tic:016d}"
    folders = "/".join(target[j:j+4] for j in range(0, 16, 4))
    prefix = f"tess/public/tid/s{sector:04d}/{folders}/"
    rows = list_open_data_keys(prefix, max_keys=1000)
    if len(rows) == 1000:
        raise RuntimeError(f"Unsupported paginated listing for TIC {tic}, sector {sector}")
    return sorted(row["key"] for row in rows if row["key"].endswith("_lc.fits"))


def read_sector(key: str):
    if not key.startswith("tess/public/tid/") or not key.endswith("_lc.fits"):
        raise ValueError("Expected a TESS SPOC light curve key")
    with open_fits(key) as buffer:
        return read_tess_lightcurve(buffer).remove_nans()


def qlp_lightcurve_keys(tic: int, sector: int) -> list[str]:
    """List MIT QLP FFI products; use only when the primary product is absent."""
    if not 1 <= tic < 10**16 or not 1 <= sector <= 9999:
        raise ValueError("Expected a positive TIC ID and sector")
    target = f"{tic:016d}"
    folders = "/".join(target[j:j+4] for j in range(0, 16, 4))
    rows = list_open_data_keys(f"mast/hlsp/qlp/s{sector:04d}/{folders}/", max_keys=1000)
    if len(rows) == 1000:
        raise RuntimeError(f"Unsupported paginated QLP listing for TIC {tic}, sector {sector}")
    return sorted(row["key"] for row in rows if row["key"].endswith("_llc.fits"))


def read_qlp_sector(key: str):
    from lightkurve.io.qlp import read_qlp_lightcurve

    if not key.startswith("mast/hlsp/qlp/") or not key.endswith("_llc.fits"):
        raise ValueError("Expected a TESS QLP light curve key")
    with open_fits(key) as buffer:
        return read_qlp_lightcurve(buffer).remove_nans()
