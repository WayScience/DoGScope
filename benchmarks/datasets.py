"""
Loaders for the three public benchmark datasets.

Data is cached under ``~/.cache/dogscope/data`` (override with the
``DOGSCOPE_DATA`` environment variable). Nothing here touches any private data.

* BBBC018 -- 56 HT29 fields x 3 channels, Cellomics DIB, 512 x 512, 12-bit.
* RODARE 3001 -- HeLaCytoNuc test split, 8-bit RGB (R = cytoplasm, B = nuclei).
* BBBC006 -- U2OS z-stacks, 16-bit TIFF, 696 x 520; z = 16 is the optimal focus
  and planes 11-23 are the expert's in-focus ground truth.
"""

from __future__ import annotations

import csv
import io
import os
import re
import time
import urllib.error
import urllib.request
import zipfile
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import numpy as np
import tifffile

DATA = Path(os.environ.get("DOGSCOPE_DATA", Path.home() / ".cache/dogscope/data"))

BBBC018_URL = "https://data.broadinstitute.org/bbbc/BBBC018/BBBC018_v1_images.zip"
BBBC006_URL = (
    "https://data.broadinstitute.org/bbbc/BBBC006/BBBC006_v1_images_z_{z:02d}.zip"
)
BBBC006_COUNTS_URL = (
    "https://data.broadinstitute.org/bbbc/BBBC006/BBBC006_v1_counts.csv"
)
RODARE_TEST_URL = (
    "https://rodare.hzdr.de/api/files/fae71336-c6d2-45b2-ae65-416c8f57b5a0/"
    "HeLaCytoNuc_test.zip"
)
RODARE_TEST_MD5 = "de45497da77317486f6ed51224a8e3d5"


def download(url: str, path: Path) -> Path:
    """Download ``url`` to ``path`` unless it is already there."""
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(path.suffix + ".part")
        urllib.request.urlretrieve(url, tmp)
        tmp.rename(path)
    return path


# ---------------------------------------------------------------- BBBC018
def bbbc018() -> Iterator[tuple[str, str, np.ndarray]]:
    """Yield ``(well_index, channel, image)`` for every BBBC018 image."""
    archive = download(BBBC018_URL, DATA / "BBBC018/BBBC018_v1_images.zip")
    with zipfile.ZipFile(archive) as z:
        for name in sorted(z.namelist()):
            match = re.search(r"(\d{5})-(DNA|actin|pH3)\.DIB$", name)
            if not match:
                continue
            raw = z.read(name)
            # 40-byte BITMAPINFOHEADER (+ Cellomics extras); pixels are the
            # trailing 512*512 little-endian uint16 values, stored bottom-up.
            pixels = np.frombuffer(raw[-512 * 512 * 2 :], dtype="<u2")
            yield match[1], match[2], pixels.reshape(512, 512)[::-1].copy()


# ----------------------------------------------------------------- RODARE
def rodare_test() -> Iterator[tuple[str, str, np.ndarray]]:
    """Yield ``(file stem, channel, image)`` for nuclei (B) and cytoplasm (R)."""
    archive = download(RODARE_TEST_URL, DATA / "rodare3001/HeLaCytoNuc_test.zip")
    with zipfile.ZipFile(archive) as z:
        for name in sorted(z.namelist()):
            if name.startswith("images/") and name.endswith(".tif"):
                rgb = tifffile.imread(io.BytesIO(z.read(name)))
                stem = Path(name).stem
                yield stem, "nuclei", rgb[..., 2].copy()
                yield stem, "cytoplasm", rgb[..., 0].copy()


# ----------------------------------------------------------------- BBBC006
def _zip_url_size(url: str) -> int:
    request = urllib.request.Request(url, method="HEAD")
    with urllib.request.urlopen(request) as response:
        return int(response.headers["Content-Length"])


class RemoteZip(io.RawIOBase):
    """Seekable HTTP range reader so single zip members can be read cheaply."""

    def __init__(self, url: str) -> None:
        self.url = url
        self.size = _zip_url_size(url)
        self.pos = 0

    def seekable(self) -> bool:
        return True

    def readable(self) -> bool:
        return True

    def tell(self) -> int:
        return self.pos

    def seek(self, offset: int, whence: int = 0) -> int:
        base = {0: 0, 1: self.pos, 2: self.size}[whence]
        self.pos = base + offset
        return self.pos

    def read(self, size: int = -1) -> bytes:
        if size < 0 or self.pos + size > self.size:
            size = self.size - self.pos
        if size <= 0:
            return b""
        request = urllib.request.Request(
            self.url, headers={"Range": f"bytes={self.pos}-{self.pos + size - 1}"}
        )
        for attempt in range(6):
            try:
                with urllib.request.urlopen(request, timeout=60) as response:
                    data = response.read()
                break
            except (urllib.error.URLError, TimeoutError):
                if attempt == 5:
                    raise
                time.sleep(2**attempt)
        self.pos += len(data)
        return data

    def readinto(self, buffer: Any) -> int:
        data = self.read(len(buffer))
        buffer[: len(data)] = data
        return len(data)


def bbbc006_fields() -> list[tuple[str, int, int]]:
    """
    ``(well, site, nuclei count)`` for every BBBC006 field of view, sorted by well.

    The count is the dataset's own automated nucleus count at the optimal focus
    (z = 16), from ``BBBC006_v1_counts.csv``.
    """
    path = download(BBBC006_COUNTS_URL, DATA / "BBBC006/BBBC006_v1_counts.csv")
    with path.open(newline="") as handle:
        rows = [
            (
                row["Image_Metadata_Well"],
                int(row["Image_Metadata_Site"]),
                int(row["Image_Count_Nuclei"]),
            )
            for row in csv.DictReader(handle)
        ]
    return sorted(rows)


def bbbc006_planes(
    z: int, fields: list[tuple[str, int, int]]
) -> dict[tuple[str, int], np.ndarray]:
    """
    Read the Hoechst (w1) image of each ``(well, site, _)`` at focal plane ``z``.

    Uses HTTP range requests against the 800 MB plane archive, and caches each
    image as a TIFF so repeat runs are offline.
    """
    cache = DATA / "BBBC006/planes" / f"z{z:02d}"
    cache.mkdir(parents=True, exist_ok=True)
    wanted = {(well, site): cache / f"{well}_s{site}.tif" for well, site, _ in fields}
    missing = [key for key, path in wanted.items() if not path.exists()]
    if missing:
        with zipfile.ZipFile(RemoteZip(BBBC006_URL.format(z=z))) as archive:
            members = {}
            for name in archive.namelist():
                match = re.search(r"_([a-p]\d\d)_s(\d)_w1[0-9a-f]{8}-", name)
                if match:
                    members[(match[1], int(match[2]))] = name
            for key in missing:
                wanted[key].write_bytes(archive.read(members[key]))
    return {key: tifffile.imread(path) for key, path in wanted.items()}
