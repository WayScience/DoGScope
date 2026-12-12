"""
dogscope: whole-image difference-of-Gaussians blob features for image quality
control, as per-image table columns.
"""

from importlib.metadata import PackageNotFoundError, version

from .api import (
    Blobs,
    Reference,
    Settings,
    detect_blobs,
    fit_reference,
    measure,
    measure_batch,
    measure_image,
)

try:
    __version__ = version("dogscope")
except PackageNotFoundError:  # running from a source tree that is not installed
    __version__ = "0+unknown"

__all__ = [
    "Blobs",
    "Reference",
    "Settings",
    "__version__",
    "detect_blobs",
    "fit_reference",
    "measure",
    "measure_batch",
    "measure_image",
]
