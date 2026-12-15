"""
Tests for the Python API.
"""

import math

import numpy as np
import pytest

import dogscope as d
from tests.conftest import make_field

EXPECTED_COLUMNS = [
    "BrightBlobCount",
    "DarkBlobCount",
    "BrightBlobDensity",
    "DarkBlobDensity",
    "DarkBrightRatio",
    "BrightBlobMeanResponse",
    "DarkBlobMeanResponse",
    "BrightBlobMeanSigma",
    "DarkBlobMeanSigma",
    "PatchDensityCV",
    "PatchEmptyFraction",
]


def test_columns_follow_naming_convention(field: np.ndarray) -> None:
    columns = d.measure_image(field, "DNA")
    assert list(columns) == [f"DoG_{m}_DNA" for m in EXPECTED_COLUMNS]
    assert all(isinstance(v, float) for v in columns.values())
    assert columns["DoG_BrightBlobCount_DNA"] > 0


def test_scale_columns_are_appended(field: np.ndarray) -> None:
    columns = d.measure_image(field, "DNA", scale_columns=True)
    names = list(columns)
    assert len(names) == len(EXPECTED_COLUMNS) + 2 * 12
    assert names[len(EXPECTED_COLUMNS)] == "DoG_BrightBlobScaleCount_DNA_1"
    assert names[-1] == "DoG_DarkBlobScaleCount_DNA_12"
    bright = sum(v for k, v in columns.items() if "BrightBlobScaleCount" in k)
    assert bright == columns["DoG_BrightBlobCount_DNA"]


def test_blobs_agree_with_measurement(field: np.ndarray) -> None:
    blobs = d.detect_blobs(field)
    columns = d.measure_image(field, "X")
    assert (
        len(blobs) == columns["DoG_BrightBlobCount_X"] + columns["DoG_DarkBlobCount_X"]
    )
    assert blobs.bright.sum() == columns["DoG_BrightBlobCount_X"]
    assert blobs.x_px.max() < field.shape[1]
    assert blobs.y_px.max() < field.shape[0]
    assert set(np.unique(blobs.scale_bin)) <= set(range(12))


def test_bright_blobs_found_at_planted_positions() -> None:
    # Amplitude stays below the noise's 99.5th percentile (~58) so the
    # percentile normalisation does not clip the bump tops flat.
    rng = np.random.default_rng(11)
    image = rng.gamma(40.0, 1.0, (400, 400)).astype(np.float32)
    yy, xx = np.mgrid[:400, :400]
    planted = [(70, 80), (90, 300), (200, 190), (310, 60), (330, 330), (160, 340)]
    for cy, cx in planted:
        image += 22 * np.exp(-((yy - cy) ** 2 + (xx - cx) ** 2) / (2 * 7**2))
    blobs = d.detect_blobs(image)
    for cy, cx in planted:
        near = (np.hypot(blobs.y_px - cy, blobs.x_px - cx) < 5) & blobs.bright
        assert near.any(), f"no bright blob near {(cy, cx)}"
        best = np.argmax(np.where(near, -blobs.response, -np.inf))
        assert 5 < blobs.sigma_px[best] < 16


def test_intensity_scale_and_offset_do_not_matter(field: np.ndarray) -> None:
    base = d.measure_image(field)
    rescaled = d.measure_image(field.astype(np.float64) * 37.0 + 1000.0)
    for key, value in base.items():
        assert rescaled[key] == pytest.approx(value, rel=1e-3, abs=1e-6, nan_ok=True), (
            key
        )


def test_inverting_swaps_bright_and_dark() -> None:
    bright = d.detect_blobs(make_field(3))
    flipped = d.detect_blobs(make_field(3).max() - make_field(3))
    assert len(bright) == len(flipped)
    assert bright.bright.sum() == (~flipped.bright).sum()


def test_integer_dtypes_match_float(field: np.ndarray) -> None:
    ints = np.round(field * 10).astype(np.uint16)
    a = d.measure_image(ints)
    b = d.measure_image(ints.astype(np.float32))
    assert a == b


def test_non_contiguous_input_is_accepted(field: np.ndarray) -> None:
    padded = np.zeros((field.shape[0], field.shape[1] * 2), dtype=np.float32)
    padded[:, ::2] = field
    view = padded[:, ::2]
    assert not view.flags.c_contiguous
    assert d.measure_image(view) == d.measure_image(field)


def test_flat_image_has_nan_ratios_not_errors() -> None:
    columns = d.measure_image(np.full((200, 200), 5.0, dtype=np.float32), "Flat")
    assert columns["DoG_BrightBlobCount_Flat"] == 0
    assert math.isnan(columns["DoG_DarkBrightRatio_Flat"])
    assert math.isnan(columns["DoG_BrightBlobMeanSigma_Flat"])
    assert columns["DoG_PatchEmptyFraction_Flat"] == 1.0


def test_multi_channel_measure_merges_columns(field: np.ndarray) -> None:
    columns = d.measure({"DNA": field, "Actin": make_field(9)})
    assert len(columns) == 2 * len(EXPECTED_COLUMNS)
    assert "DoG_BrightBlobCount_Actin" in columns


def test_batch_matches_serial_and_keeps_order() -> None:
    items = [{"DNA": make_field(seed)} for seed in range(6)]
    serial = [d.measure(item) for item in items]
    parallel = d.measure_batch(items, max_workers=4)
    for a, b in zip(serial, parallel, strict=True):
        assert a == pytest.approx(b, nan_ok=True)


def test_settings_change_results(field: np.ndarray) -> None:
    default = d.measure_image(field)
    stricter = d.measure_image(field, settings=d.Settings(threshold=0.15))
    assert (
        stricter["DoG_BrightBlobCount_Image"] + stricter["DoG_DarkBlobCount_Image"]
        < default["DoG_BrightBlobCount_Image"] + default["DoG_DarkBlobCount_Image"]
    )
    # grid only changes the spatial summaries
    gridded = d.measure_image(field, settings=d.Settings(grid=2))
    assert gridded["DoG_BrightBlobCount_Image"] == default["DoG_BrightBlobCount_Image"]
    assert gridded["DoG_PatchDensityCV_Image"] != default["DoG_PatchDensityCV_Image"]


@pytest.mark.parametrize(
    ("settings", "message"),
    [
        (d.Settings(octaves=0), "at least 1"),
        (d.Settings(scales=2.5), "integer"),  # ty: ignore[invalid-argument-type]
        (d.Settings(grid=-1), "at least 1"),
        (d.Settings(pool=float("nan")), "finite"),
        (d.Settings(sigma=float("inf")), "finite"),
        (d.Settings(pool=0.5), "pool"),
        (d.Settings(threshold=0.0), "threshold"),
        (d.Settings(edge_ratio=1.0), "edge_ratio"),
        (d.Settings(pseudocount=-1), "pseudocount"),
        (d.Settings(octaves=30), "at most 16"),
        (d.Settings(pool=1, octaves=7), "too small"),
        (d.Settings(grid=1000), "grid"),
    ],
)
def test_bad_settings_raise_value_error(
    field: np.ndarray, settings: d.Settings, message: str
) -> None:
    with pytest.raises(ValueError, match=message):
        d.measure_image(field, settings=settings)


def test_bad_images_raise_value_error(field: np.ndarray) -> None:
    with pytest.raises(ValueError, match="2D"):
        d.measure_image(field[0])
    with pytest.raises(ValueError, match="2D"):
        d.measure_image(np.stack([field, field]))
    with pytest.raises(ValueError, match="numeric"):
        d.measure_image(np.array([["a"] * 200] * 200))
    bad = field.copy()
    bad[3, 3] = np.nan
    with pytest.raises(ValueError, match="NaN"):
        d.measure_image(bad)
    with pytest.raises(ValueError, match="too small"):
        d.measure_image(field[:30, :30])
    with pytest.raises(ValueError, match="at least one"):
        d.measure_image(np.empty((0, 5)))


def test_unknown_reference_channel_is_rejected(field: np.ndarray) -> None:
    ref = d.fit_reference([field])
    with pytest.raises(ValueError, match="unknown images"):
        d.measure({"DNA": field}, references={"Actin": ref})


def test_reference_roundtrip_and_js(field: np.ndarray, tmp_path) -> None:  # noqa: ANN001
    reference = d.fit_reference([make_field(s) for s in range(4)])
    assert reference.bright_images == 4
    assert sum(reference.bright) == pytest.approx(1.0)
    assert len(reference.bright) == 12

    path = tmp_path / "ref.json"
    reference.save(path)
    assert d.Reference.load(path) == reference

    columns = d.measure_image(field, "DNA", reference=reference)
    assert 0 <= columns["DoG_BrightBlobJS_DNA"] <= 1
    # a field of much larger blobs sits further from the reference
    coarse = d.measure_image(make_field(0, blob_sigma=14.0), "DNA", reference=reference)
    assert coarse["DoG_BrightBlobJS_DNA"] > columns["DoG_BrightBlobJS_DNA"]


def test_reference_rejects_mismatched_settings(field: np.ndarray) -> None:
    reference = d.fit_reference([field])
    with pytest.raises(ValueError, match="refit"):
        d.measure_image(field, reference=reference, settings=d.Settings(sigma=2.4))
    # grid and pseudocount do not affect the reference
    d.measure_image(
        field, reference=reference, settings=d.Settings(grid=3, pseudocount=1)
    )


def test_reference_document_is_validated(tmp_path) -> None:  # noqa: ANN001
    with pytest.raises(ValueError, match=r"not a dogscope.reference"):
        d.Reference.from_dict({"format": "other"})
    path = tmp_path / "bad.json"
    path.write_text("{}")
    with pytest.raises(ValueError, match=r"not a dogscope.reference"):
        d.Reference.load(path)


def test_fit_reference_needs_images() -> None:
    with pytest.raises(ValueError, match="at least one"):
        d.fit_reference([])


def test_resolved_settings_fill_defaults() -> None:
    resolved = d.Settings(sigma=2.0).resolved()
    assert resolved["sigma"] == 2.0
    assert resolved["octaves"] == 4
    assert set(resolved) >= set(d.api.DETECTION_SETTINGS)
