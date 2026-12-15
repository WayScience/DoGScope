"""
Property tests: generated inputs must either work or fail with a ValueError.

These are generated concrete examples, not proofs. They exist to catch panics,
out-of-range summaries, and broken invariances that hand-picked images miss.
"""

import math

import numpy as np
import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

import dogscope as d
from dogscope import _native

SLOW = settings(
    max_examples=40,
    deadline=None,
    suppress_health_check=[HealthCheck.too_slow, HealthCheck.data_too_large],
)

finite = st.floats(allow_nan=False, allow_infinity=False, width=32)


@st.composite
def images(draw: st.DrawFn) -> np.ndarray:
    sizes = st.one_of(st.integers(180, 300), st.integers(180, 300), st.integers(1, 300))
    height = draw(sizes)
    width = draw(sizes)
    seed = draw(st.integers(0, 2**32 - 1))
    kind = draw(st.sampled_from(["noise", "blobs", "constant", "ramp"]))
    rng = np.random.default_rng(seed)
    if kind == "constant":
        return np.full((height, width), draw(finite), dtype=np.float32)
    if kind == "ramp":
        return np.tile(np.linspace(0, 1, width, dtype=np.float32), (height, 1))
    image = rng.gamma(2.0, 10.0, (height, width)).astype(np.float32)
    if kind == "blobs":
        yy, xx = np.mgrid[:height, :width]
        for _ in range(draw(st.integers(1, 30))):
            cy, cx = rng.integers(0, height), rng.integers(0, width)
            sigma = rng.uniform(2, 12)
            image += 100 * np.exp(-((yy - cy) ** 2 + (xx - cx) ** 2) / (2 * sigma**2))
    return image


@SLOW
@given(image=images())
def test_measurements_are_internally_consistent(image: np.ndarray) -> None:
    try:
        columns = d.measure_image(image, "X", scale_columns=True)
    except ValueError as error:
        assert "too small" in str(error)
        return
    bright = columns["DoG_BrightBlobCount_X"]
    dark = columns["DoG_DarkBlobCount_X"]
    assert bright >= 0
    assert dark >= 0
    assert bright == int(bright)
    assert dark == int(dark)
    assert columns["DoG_BrightBlobDensity_X"] >= 0
    assert columns["DoG_DarkBlobDensity_X"] >= 0
    assert 0 <= columns["DoG_PatchEmptyFraction_X"] <= 1
    cv = columns["DoG_PatchDensityCV_X"]
    assert math.isnan(cv) or cv >= 0
    if bright + dark == 0:
        assert math.isnan(columns["DoG_DarkBrightRatio_X"])
    else:
        assert columns["DoG_DarkBrightRatio_X"] > 0
    bright_bins = sum(v for k, v in columns.items() if "BrightBlobScaleCount" in k)
    dark_bins = sum(v for k, v in columns.items() if "DarkBlobScaleCount" in k)
    assert (bright_bins, dark_bins) == (bright, dark)


@SLOW
@given(image=images(), exponent=st.integers(-10, 10))
def test_power_of_two_gain_changes_nothing(image: np.ndarray, exponent: int) -> None:
    gain = np.float32(2.0**exponent)
    scaled = (image * gain).astype(np.float32)
    if not np.array_equal(scaled / gain, image):  # overflow/underflow lost bits
        return
    try:
        a = d.measure_image(image)
    except ValueError:
        with pytest.raises(ValueError, match=r"."):
            d.measure_image(scaled)
        return
    b = d.measure_image(scaled)
    assert a.keys() == b.keys()
    for key, value in a.items():
        assert b[key] == pytest.approx(value, rel=1e-6, abs=1e-12, nan_ok=True), key


def maybe_float(low: float, high: float) -> st.SearchStrategy[float | None]:
    """A bounded float, None, or an awkward non-finite value."""
    return st.one_of(
        st.none(),
        st.floats(low, high),
        st.sampled_from([math.nan, math.inf, -math.inf]),
    )


@SLOW
@given(
    pool=maybe_float(-5, 50),
    sigma=maybe_float(-5, 20),
    octaves=st.one_of(st.none(), st.integers(-3, 20)),
    scales=st.one_of(st.none(), st.integers(-3, 12)),
    threshold=maybe_float(-1, 1),
    edge_ratio=maybe_float(-5, 100),
    grid=st.one_of(st.none(), st.integers(-3, 400)),
    pseudocount=maybe_float(-2, 5),
)
def test_any_settings_run_or_raise_value_error(**kwargs: float | None) -> None:
    image = np.random.default_rng(0).gamma(2.0, 10.0, (150, 170)).astype(np.float32)
    settings = d.Settings(**kwargs)  # ty: ignore[invalid-argument-type]
    try:
        columns = d.measure_image(image, settings=settings)
    except ValueError:
        return
    assert all(isinstance(v, float) for v in columns.values())


@SLOW
@given(
    counts=st.lists(st.integers(0, 10_000), min_size=1, max_size=40),
    weights=st.data(),
)
def test_js_distance_is_a_bounded_distance(
    counts: list[int], weights: st.DataObject
) -> None:
    probabilities = weights.draw(
        st.lists(
            st.floats(0, 1, allow_nan=False),
            min_size=len(counts),
            max_size=len(counts),
        )
    )
    value = _native.js_distance(counts, probabilities)
    if sum(counts) == 0 or sum(probabilities) == 0:
        assert math.isnan(value)
        return
    assert 0.0 <= value <= 1.0
    # symmetric: swap roles using scaled counts (probabilities are scale-free)
    total = sum(probabilities)
    scaled = [p / total for p in probabilities]
    assert _native.js_distance(counts, probabilities) == pytest.approx(
        _native.js_distance(counts, scaled), abs=1e-9
    )
    # zero against itself
    assert _native.js_distance(counts, [float(c) for c in counts]) < 1e-6
