"""Fetch one public archive FITS object into a bounded in-memory buffer."""

from contextlib import contextmanager
from io import BytesIO
from urllib.parse import quote

import requests

from src.stream_check import S3_BASE

MAX_FILE_BYTES = 32 * 1024 * 1024


class _ArchiveBuffer(BytesIO):
    """Preserve filename checks used by Lightkurve after Astropy closes the file."""

    def __init__(self, key):
        super().__init__()
        self.name = key

    def __contains__(self, marker):
        return isinstance(marker, str) and marker in self.name


@contextmanager
def open_fits(key):
    with _ArchiveBuffer(key) as buffer:
        with requests.get(f"{S3_BASE}/{quote(key)}", stream=True, timeout=(10, 30)) as response:
            response.raise_for_status()
            for chunk in response.iter_content(128 * 1024):
                if buffer.tell() + len(chunk) > MAX_FILE_BYTES:
                    raise ValueError(f"Archive FITS exceeds memory limit: {key}")
                buffer.write(chunk)
        buffer.seek(0)
        yield buffer
