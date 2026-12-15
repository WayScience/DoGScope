"""
Independent NumPy/SciPy/scikit-image implementation of the dogscope detector.

This exists only to check the Rust core. It is written from the algorithm
description (robust intensity standardisation, area pooling, SIFT-style Gaussian
and DoG pyramid, 26-neighbour extrema, Hessian edge test), using library
routines rather than the hand-written kernels in ``crates/dogscope_core``.
"""

from __future__ import annotations

import numpy as np
from scipy import ndimage
from skimage.transform import resize_local_mean

BORDER = 2


def _standardize(image: np.ndarray) -> np.ndarray:
    """Clip at the 0.5th/99.5th percentiles, center on the median, scale to RMS."""
    low, high = np.percentile(image, [0.5, 99.5])
    if high <= low:
        return np.zeros_like(image, dtype=np.float32)
    clipped = np.clip(image, low, high).astype(np.float64)
    median = float(np.median(clipped))
    # root-mean-square deviation from the median, as in the Rust core
    deviation = float(np.sqrt(((clipped - median) ** 2).mean()))
    if deviation <= 0:
        return np.zeros_like(image, dtype=np.float32)
    return ((clipped - median) / deviation).astype(np.float32)


def detect(
    image: np.ndarray,
    *,
    pool: float = 1.0,
    sigma: float = 1.6,
    octaves: int = 4,
    scales: int = 3,
    threshold: float = 0.05,
    edge_ratio: float = 10.0,
) -> np.ndarray:
    """Return an (n, 5) float64 array: x_px, y_px, sigma_px, response, scale_bin."""
    height, width = image.shape
    image = _standardize(image.astype(np.float32))

    new_h = max(int(np.floor(height / pool + 0.5)), 1)
    new_w = max(int(np.floor(width / pool + 0.5)), 1)
    if (new_h, new_w) != (height, width):
        image = resize_local_mean(image, (new_h, new_w), grid_mode=True).astype(
            np.float32
        )
    sx, sy = width / new_w, height / new_h
    smean = np.sqrt(sx * sy)
    edge_limit = (edge_ratio + 1) ** 2 / edge_ratio

    base = ndimage.gaussian_filter(image, sigma, mode="reflect", truncate=4.0)
    rows = []
    for octave in range(octaves):
        gaussians = [base]
        for layer in range(1, scales + 3):
            target = sigma * 2 ** (layer / scales)
            added = target * np.sqrt(1 - 2 ** (-2 / scales))
            gaussians.append(
                ndimage.gaussian_filter(
                    gaussians[-1], added, mode="reflect", truncate=4.0
                )
            )
        dogs = np.stack([b - a for a, b in zip(gaussians[:-1], gaussians[1:])])
        stack = dogs
        _, h, w = stack.shape
        if h > 2 * BORDER and w > 2 * BORDER:
            for layer in range(1, scales + 1):
                cube = stack[layer - 1 : layer + 2]
                center = cube[1]
                mx = ndimage.maximum_filter(cube, size=3, mode="nearest")[1]
                mn = ndimage.minimum_filter(cube, size=3, mode="nearest")[1]
                # strictness: the center must not tie with any neighbour
                ys, xs = np.nonzero(
                    (np.abs(center) >= np.float32(threshold))
                    & ((center == mx) | (center == mn))
                )
                for y, x in zip(ys, xs):
                    if not (BORDER <= y < h - BORDER and BORDER <= x < w - BORDER):
                        continue
                    neigh = cube[:, y - 1 : y + 2, x - 1 : x + 2].ravel()
                    value = center[y, x]
                    others = np.delete(neigh, 13)
                    if center[y, x] > 0 and not np.all(value > others):
                        continue
                    if center[y, x] < 0 and not np.all(value < others):
                        continue
                    c = center
                    dxx = c[y, x + 1] + c[y, x - 1] - 2 * c[y, x]
                    dyy = c[y + 1, x] + c[y - 1, x] - 2 * c[y, x]
                    dxy = (
                        c[y + 1, x + 1]
                        - c[y + 1, x - 1]
                        - c[y - 1, x + 1]
                        + c[y - 1, x - 1]
                    ) / 4
                    det = dxx * dyy - dxy * dxy
                    tr = dxx + dyy
                    if det <= 0 or tr * tr >= np.float32(edge_limit) * det:
                        continue
                    stride = 2**octave
                    nominal = sigma * 2 ** (octave + layer / scales)
                    rows.append(
                        (
                            (x * stride + 0.5) * sx,
                            (y * stride + 0.5) * sy,
                            nominal * smean,
                            float(value),
                            octave * scales + layer - 1,
                        )
                    )
        base = gaussians[scales][::2, ::2]
    return np.array(rows, dtype=np.float64).reshape(-1, 5)
