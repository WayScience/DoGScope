"""
Parity between the Rust core and an independent SciPy/scikit-image version.

The reference in ``tests/reference_impl.py`` is written from the algorithm
description and uses library routines, so agreement here is evidence that the
hand-written Rust blur, pooling, percentile and extremum code does what it says.
"""

import numpy as np
import pytest

import dogscope as d
from tests import reference_impl
from tests.conftest import make_field

CASES = [
    {},
    {"pool": 1.0, "octaves": 3},
    {"pool": 1.5, "sigma": 2.0, "scales": 4, "threshold": 0.002},
    {"pool": 3.0, "octaves": 3, "edge_ratio": 5.0},
    {"pool": 2.5, "sigma": 1.2, "scales": 2, "threshold": 0.003, "octaves": 3},
]


def _sorted(rows: np.ndarray) -> np.ndarray:
    return rows[np.lexsort((rows[:, 0], rows[:, 1], rows[:, 4]))]


@pytest.mark.parametrize("seed", [0, 1, 2])
@pytest.mark.parametrize("kwargs", CASES)
def test_rust_matches_scipy_reference(seed: int, kwargs: dict) -> None:
    image = make_field(seed, shape=(301, 413))
    blobs = d.detect_blobs(image, d.Settings(**kwargs))
    rust = _sorted(
        np.column_stack(
            [blobs.x_px, blobs.y_px, blobs.sigma_px, blobs.response, blobs.scale_bin]
        )
    )
    expected = _sorted(reference_impl.detect(image, **kwargs))

    assert len(expected) > 5, "the case should exercise real detections"
    assert rust.shape == expected.shape
    np.testing.assert_array_equal(rust[:, 4], expected[:, 4])
    np.testing.assert_allclose(rust[:, :3], expected[:, :3], rtol=0, atol=1e-9)
    np.testing.assert_allclose(rust[:, 3], expected[:, 3], rtol=0, atol=2e-6)
