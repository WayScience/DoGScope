"""Type stubs for the native extension module dogscope._native."""

from collections.abc import Mapping
from typing import Any

import numpy as np
import numpy.typing as npt

def default_params() -> dict[str, float | int]: ...
def detect_blobs(
    image: npt.NDArray[np.float32],
    settings: Mapping[str, Any] | None = None,
) -> dict[str, npt.NDArray[Any]]: ...
def measure(
    image: npt.NDArray[np.float32],
    name: str,
    scale_columns: bool = False,
    reference: tuple[list[float], list[float]] | None = None,
    settings: Mapping[str, Any] | None = None,
) -> dict[str, Any]: ...
def build_reference(
    counts: list[tuple[list[int], list[int]]],
) -> tuple[list[float], list[float], int, int]: ...
def js_distance(counts: list[int], probabilities: list[float]) -> float: ...
