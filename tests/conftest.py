"""
conftest.py for pytest configuration and shared synthetic images.
"""

import numpy as np
import pytest


def make_field(
    seed: int = 0,
    shape: tuple[int, int] = (260, 348),
    n_blobs: int = 40,
    blob_sigma: float = 5.0,
    *,
    dark: bool = False,
) -> np.ndarray:
    """A noisy field with Gaussian blobs, loosely like stained nuclei."""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[: shape[0], : shape[1]]
    image = rng.gamma(40.0, 1.0, shape)
    for _ in range(n_blobs):
        cy = rng.integers(10, shape[0] - 10)
        cx = rng.integers(10, shape[1] - 10)
        amplitude = rng.uniform(40, 200)
        sigma = blob_sigma * rng.uniform(0.7, 1.6)
        bump = np.exp(-((yy - cy) ** 2 + (xx - cx) ** 2) / (2 * sigma**2))
        image += -amplitude * bump if dark else amplitude * bump
    return image.astype(np.float32)


@pytest.fixture
def field() -> np.ndarray:
    return make_field()
