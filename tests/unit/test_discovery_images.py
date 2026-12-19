"""M9 · R11 · T16. Synthetic GeoTIFFs test file readability, never classifier quality."""

from base64 import b64encode
from io import BytesIO

import numpy as np
import pytest
import tifffile
from research_navigator.discovery_images import inspect_images


def inspect(files, minimum=1):
    return inspect_images([b64encode(f).decode("ascii") for f in files], minimum)


def test_renaming_a_jpeg_does_not_give_geotiff_readiness():
    result = inspect([b"\xff\xd8\xff\xe0not a TIFF"])
    assert result["outcome"] == "insufficient"
    assert result["complete"] == 0
    assert sum(result["issues"].values()) == 1


SCALE = (33550, "d", 3, (10, 10, 0), False)
ORIGIN = (33922, "d", 6, (0, 0, 0, 500000, 5500000, 0), False)
CRS = (34735, "H", 12, (1, 1, 0, 2, 1024, 0, 1, 1, 3072, 0, 1, 32632), False)
GEO = [SCALE, ORIGIN, CRS]


def chip(offset=1, *, geo=GEO, shape=(64, 64, 13), planar=1, blank=None, **kwargs):
    pixels = np.arange(np.prod(shape), dtype=np.uint16).reshape(shape) + offset
    if blank is not None:
        pixels[..., 2] = blank
    output = BytesIO()
    tifffile.imwrite(
        output,
        pixels if planar == 1 else pixels.transpose(2, 0, 1),
        planarconfig=planar,
        photometric="minisblack",
        metadata=None,
        extratags=geo,
        **kwargs,
    )
    return output.getvalue()


def test_distinct_real_pixels_form_receipt_without_metadata_or_location():
    first = chip(description="private place")
    duplicate = chip(planar=2, rowsperstrip=16)
    other = chip(42, compression="deflate")
    result = inspect([first, duplicate, other], 2)
    assert result == {
        "kind": "geotiff",
        "rows": 3,
        "minimum": 2,
        "complete": 2,
        "outcome": "ready",
        "issues": {"Duplicate pixels": 1},
        "sha256": result["sha256"],
    }
    assert len(result["sha256"]) == 64
    assert inspect([first, duplicate, other], 3)["outcome"] == "insufficient"
    assert inspect([first, duplicate, other])["sha256"] == result["sha256"]
    assert inspect([other, duplicate, first])["sha256"] != result["sha256"]


def test_spatial_metadata_must_include_crs_and_valid_transform():
    result = inspect(
        [
            chip(geo=g)
            for g in [
                [],
                [SCALE, ORIGIN],
                [CRS],
                [CRS, SCALE],
                [CRS, ORIGIN, (33550, "d", 3, (0, 0, 0), False)],
                [CRS, SCALE, (33922, "d", 6, (0, 0, 0, 20000, float("nan"), 0), False)],
            ]
        ]
    )
    assert result["issues"] == {"Missing or invalid georeferencing": 6}
    assert result["complete"] == 0


def test_3_band_wrong_size_or_rgb_nodata_do_not_pass_as_usable_eurosat_patches():
    result = inspect(
        [chip(shape=(64, 64, 3)), chip(shape=(32, 64, 13)), chip(blank=0), chip(blank=170)]
    )
    assert result["complete"] == 0
    assert result["issues"] == {
        "Expected 64 × 64 pixels and 13 bands": 2,
        "Missing, invalid or constant RGB": 2,
    }


def test_truncated_or_multi_page_file_does_not_pass():
    multi = BytesIO(chip())
    tifffile.imwrite(multi, np.ones((3, 3), dtype=np.uint16), append=True)
    result = inspect([chip()[:-16], multi.getvalue(), b"II*\0"])
    assert result["complete"] == 0
    assert result["issues"] == {"Unreadable or unsupported TIFF": 3}


@pytest.mark.parametrize("bad", [True, 1.0, 0, -1, 81, "1"])
def test_threshold_is_bounded_integer(bad):
    with pytest.raises(ValueError):
        inspect([b"unknown"], bad)


@pytest.mark.parametrize(
    "bad",
    [
        None,
        [],
        [None],
        ["!"],
        [""],
        ["YWJj"] * 81,
        "YWJj",
        [b64encode(bytes(1_000_001)).decode()],
        [b64encode(bytes(1_000_000)).decode()] * 11,
    ],
)
def test_input_bounds_and_invalid_encoding_rejected_before_a_receipt(bad):
    with pytest.raises(ValueError):
        inspect_images(bad, 1)


def test_channel_first_shape_cannot_hide_64_interleaved_bands():
    assert inspect([chip(shape=(13, 64, 64))])["complete"] == 0
