"""M9 · R11 · T16. In-memory EuroSAT multispectral GeoTIFF readiness counts."""

import math
import struct
from base64 import b64decode
from collections import Counter
from hashlib import sha256
from io import BytesIO
from itertools import batched

import numpy as np
import tifffile

_UNREADABLE = "Unreadable or unsupported TIFF"
# Only the pixel layout and numeric GeoTIFF keys are relevant. Leave out private
# metadata, text descriptions, sub-datasets and external file references.
_TAGS = {
    256,
    257,
    258,
    259,
    262,
    266,
    273,
    277,
    278,
    279,
    284,
    317,
    322,
    323,
    324,
    325,
    338,
    339,
    33550,
    33922,
    34264,
    34735,
}


def _single_page(raw: bytes) -> BytesIO:
    """Limit parsing to a bounded, single classic TIFF directory at its original offset."""
    endian = {b"II*\0": "<", b"MM\0*": ">"}.get(raw[:4])
    if not endian:
        raise ValueError(_UNREADABLE)
    start = struct.unpack_from(endian + "I", raw, 4)[0]
    count = struct.unpack_from(endian + "H", raw, start)[0]
    end = start + 2 + count * 12
    if start < 8 or not 1 <= count <= 128 or raw[end : end + 4] != bytes(4):
        raise ValueError(_UNREADABLE)
    entries = {}
    for pos in range(start + 2, end, 12):
        tag, dtype, size = struct.unpack_from(endian + "HHI", raw, pos)
        if tag in _TAGS:
            if tag in entries or dtype not in (3, 4, 12) or not 1 <= size <= 1024:
                raise ValueError(_UNREADABLE)
            entries[tag] = raw[pos : pos + 12]
    page = BytesIO(raw)
    page.seek(start)
    page.write(struct.pack(endian + "H", len(entries)))
    page.write(b"".join(entries.values()))
    page.write(bytes(4))
    page.seek(0)
    return page


def _georeferenced(page):
    # GeoTIFF 1.x direct geographic (2048) or projected (3072) EPSG code.
    keys = page.tags.valueof(34735, ())
    if len(keys) < 8 or keys[0] != 1 or 4 + 4 * keys[3] > len(keys):
        return False
    codes = {
        key: value
        for key, location, count, value in batched(keys[4 : 4 + 4 * keys[3]], 4)
        if location == 0 and count == 1
    }
    crs_key = {1: 3072, 2: 2048}.get(codes.get(1024))
    if not 1024 <= codes.get(crs_key, 0) < 32767:
        return False

    affine = page.tags.valueof(34264, ())
    if affine:
        if len(affine) != 16 or not all(map(math.isfinite, affine)):
            return False
        det = affine[0] * affine[5] - affine[1] * affine[4]
        return math.isfinite(det) and det != 0 and tuple(affine[12:]) == (0, 0, 0, 1)
    scale = page.tags.valueof(33550, ())
    origin = page.tags.valueof(33922, ())
    return (
        len(scale) == 3
        and len(origin) == 6
        and scale[0] > 0
        and scale[1] > 0
        and all(map(math.isfinite, scale))
        and all(map(math.isfinite, origin))
    )


def _pixel_key(raw: bytes) -> bytes | str:
    """Return a canonical pixel digest or the first exclusion reason."""
    try:
        with tifffile.TiffFile(_single_page(raw), _multifile=False) as tif:
            page = tif.pages[0]
            if (page.imagewidth, page.imagelength, page.samplesperpixel) != (64, 64, 13):
                return "Expected 64 × 64 pixels and 13 bands"
            if not _georeferenced(page):
                return "Missing or invalid georeferencing"
            # Bound decoded memory before decompression, including padded tiles.
            if (
                page.compression not in (1, 8, 32946)
                or page.dtype is None
                or page.dtype.kind not in "uif"
                or page.dtype.itemsize > 4
                or page.planarconfig not in (1, 2)
                or page.tilewidth > 256
                or page.tilelength > 256
                or not page.dataoffsets
                or len(page.dataoffsets) > 832
                or len(page.dataoffsets) != len(page.databytecounts)
                or sum(page.databytecounts) > len(raw)
                or any(
                    off <= 0 or size <= 0 or off + size > len(raw)
                    for off, size in zip(page.dataoffsets, page.databytecounts)
                )
            ):
                return _UNREADABLE
            pixels = page.asarray(maxworkers=1)
            if page.planarconfig == 2:
                pixels = pixels.transpose(1, 2, 0)
            rgb = pixels[..., 1:4]  # B02, B03, B04
            if (
                not np.isfinite(rgb).all()
                or np.any(rgb <= 0)
                or np.any(np.ptp(rgb, axis=(0, 1)) == 0)
            ):
                return "Missing, invalid or constant RGB"
            return sha256(pixels.astype("<f8").tobytes()).digest()
    except Exception:  # noqa: BLE001 - isolate individual untrusted file decoding
        # A malformed image should be counted without returning any decoder
        # diagnostic, which can include file metadata or pixel values.
        return _UNREADABLE


def inspect_images(content: list[str], minimum: int) -> dict:
    """Count distinct usable patches. No names, locations, pixels or per-file hashes persist."""
    if type(minimum) is not int or not 1 <= minimum <= 80:
        raise ValueError("Choose a whole-number minimum from 1 to 80 images.")
    if not isinstance(content, list) or not 1 <= len(content) <= 80:
        raise ValueError("Select 1 to 80 GeoTIFF images.")
    total = 0
    issues = Counter()
    seen = set()
    receipt = sha256()
    for value in content:
        if not isinstance(value, str) or not 1 <= len(value) <= 1_333_336:
            raise ValueError("Select individual images up to 1 MB each.")
        try:
            raw = b64decode(value, validate=True)
        except ValueError:
            raise ValueError("Use base64-encoded image bytes.") from None
        total += len(raw)
        if len(raw) > 1_000_000 or total > 10_000_000:
            raise ValueError("Select images up to 1 MB each and 10 MB in total.")
        receipt.update(sha256(raw).digest())
        key = _pixel_key(raw)
        if isinstance(key, str):
            issues[key] += 1
        elif key in seen:
            issues["Duplicate pixels"] += 1
        else:
            seen.add(key)
    return {
        "kind": "geotiff",
        "rows": len(content),
        "complete": len(seen),
        "minimum": minimum,
        "outcome": "ready" if len(seen) >= minimum else "insufficient",
        "sha256": receipt.hexdigest(),
        "issues": dict(issues),
    }
