"""
Python API for dogscope.

The numerical work is implemented in Rust and exposed through the native
extension module ``dogscope._native``. The native import is deferred into each
function so that importing this package (for example to read its version or to
build documentation) does not require the compiled extension to be present --
only calling the functions does. Build the extension for local development with
``maturin develop`` (or ``poe develop``).

The feature family is named ``DoG``. Every column is named
``DoG_<Measure>_<ImageName>``, so the dict returned by :func:`measure` is one
row of a per-image table and can be merged with the rows of other channels.

Blobs are found with the scale-space extrema search of the Scale-Invariant
Feature Transform (SIFT): D. G. Lowe, "Distinctive image features from
scale-invariant keypoints", International Journal of Computer Vision 60(2),
91-110, 2004, doi:10.1023/B:VISI.0000029664.99615.94; and D. G. Lowe, "Object
recognition from local scale-invariant features", ICCV 1999,
doi:10.1109/ICCV.1999.790410. Please cite them when you use dogscope.
"""

from __future__ import annotations

import json
import math
from collections.abc import Iterable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any

import numpy as np

if TYPE_CHECKING:
    import numpy.typing as npt

#: Settings that change which blobs are found. A reference is only meaningful
#: for images measured with the same values.
DETECTION_SETTINGS = (
    "pool",
    "sigma",
    "octaves",
    "scales",
    "threshold",
    "edge_ratio",
)

_REFERENCE_FORMAT = "dogscope.reference"
_IMAGE_NDIM = 2
_REFERENCE_VERSION = 1


@dataclass(frozen=True)
class Settings:
    """
    Measurement settings. Any field left as ``None`` takes the core default.

    Args:
        pool (float | None):
            Area-downsampling factor; 1 keeps native pixels. Fractions allowed.
            Default 1. Larger values run faster and favour larger structures.
        sigma (float | None):
            Initial Gaussian blur in *pooled* pixels. Default 1.6.
        octaves (int | None):
            Number of scale doublings. The shortest pooled image side must be at
            least ``5 * 2**(octaves - 1)``. Default 4.
        scales (int | None):
            Gaussian intervals per octave. Default 3.
        threshold (float | None):
            Minimum absolute DoG response, in units of the clipped image's
            root-mean-square deviation from its median (see
            :func:`detect_blobs`). Default 0.05.
        edge_ratio (float | None):
            Largest allowed principal-curvature ratio. Default 10.
        grid (int | None):
            Spatial features use ``grid`` x ``grid`` equal patches. Does not
            change detection. Default 4.
        pseudocount (float | None):
            Added to both counts in the dark/bright ratio. Default 0.5.
    """

    pool: float | None = None
    sigma: float | None = None
    octaves: int | None = None
    scales: int | None = None
    threshold: float | None = None
    edge_ratio: float | None = None
    grid: int | None = None
    pseudocount: float | None = None

    def overrides(self) -> dict[str, float | int]:
        """
        Return only the fields that were set, validated for the native layer.

        Returns:
            dict[str, float | int]:
                Field name to value for every field that is not ``None``.
        """
        values = {k: v for k, v in asdict(self).items() if v is not None}
        for name, value in values.items():
            if isinstance(value, bool) or not math.isfinite(value):
                message = f"{name} must be a finite number, got {value!r}"
                raise ValueError(message)
        for name in ("octaves", "scales", "grid"):
            value = values.get(name)
            if value is None:
                continue
            if int(value) != value:
                message = f"{name} must be an integer, got {value!r}"
                raise ValueError(message)
            if value < 1:
                message = f"{name} must be at least 1, got {value!r}"
                raise ValueError(message)
            values[name] = int(value)
        return values

    def resolved(self) -> dict[str, float | int]:
        """
        Return every setting with defaults filled in.

        Returns:
            dict[str, float | int]:
                The settings the native layer will actually use.
        """
        from dogscope import _native

        return {**_native.default_params(), **self.overrides()}


@dataclass(frozen=True)
class Blobs:
    """
    Detected DoG extrema in source-pixel units.

    Attributes:
        x_px, y_px:
            Blob centers, in source pixels from the top-left corner.
        sigma_px:
            Nominal Gaussian sigma of the detecting layer, in source pixels.
        response:
            DoG value (coarser minus finer blur) at the extremum. Negative for
            a locally bright center, positive for a locally dark center.
        scale_bin:
            ``octave * scales + layer - 1``.
    """

    x_px: npt.NDArray[np.float64]
    y_px: npt.NDArray[np.float64]
    sigma_px: npt.NDArray[np.float64]
    response: npt.NDArray[np.float32]
    scale_bin: npt.NDArray[np.uint32]

    def __len__(self) -> int:
        """Return the number of blobs."""
        return len(self.x_px)

    @property
    def bright(self) -> npt.NDArray[np.bool_]:
        """Return ``True`` for blobs with a locally bright center."""
        return self.response < 0


@dataclass(frozen=True)
class Reference:
    """
    Typical blob scale distribution of one channel, for the JS columns.

    Build one with :func:`fit_reference` from images that represent acceptable
    quality, then pass it to :func:`measure`. Each image counts equally.

    Attributes:
        bright, dark:
            Mean scale probabilities (one per scale bin) for bright-center and
            dark-center blobs. All zeros when no reference image had that sign.
        bright_images, dark_images:
            Number of images that contributed to each spectrum.
        settings:
            Resolved settings used to fit the reference.
    """

    bright: tuple[float, ...]
    dark: tuple[float, ...]
    bright_images: int
    dark_images: int
    settings: Mapping[str, float | int] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable representation."""
        return {
            "format": _REFERENCE_FORMAT,
            "version": _REFERENCE_VERSION,
            "bright": list(self.bright),
            "dark": list(self.dark),
            "bright_images": self.bright_images,
            "dark_images": self.dark_images,
            "settings": dict(self.settings),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Reference:
        """
        Rebuild a reference from :meth:`to_dict` output.

        Args:
            data (Mapping[str, Any]):
                A dict produced by :meth:`to_dict`.

        Returns:
            Reference:
                The reconstructed reference.
        """
        if (
            data.get("format") != _REFERENCE_FORMAT
            or data.get("version") != _REFERENCE_VERSION
        ):
            message = f"not a {_REFERENCE_FORMAT} v{_REFERENCE_VERSION} document"
            raise ValueError(message)
        return cls(
            bright=tuple(float(v) for v in data["bright"]),
            dark=tuple(float(v) for v in data["dark"]),
            bright_images=int(data["bright_images"]),
            dark_images=int(data["dark_images"]),
            settings=dict(data.get("settings", {})),
        )

    def save(self, path: str | Path) -> None:
        """
        Write the reference as JSON.

        Args:
            path (str | Path):
                Destination file.
        """
        Path(path).write_text(json.dumps(self.to_dict(), indent=2) + "\n")

    @classmethod
    def load(cls, path: str | Path) -> Reference:
        """
        Read a reference written by :meth:`save`.

        Args:
            path (str | Path):
                JSON file.

        Returns:
            Reference:
                The loaded reference.
        """
        return cls.from_dict(json.loads(Path(path).read_text()))


def _as_image(image: npt.ArrayLike) -> npt.NDArray[np.float32]:
    """Return ``image`` as a C-contiguous float32 2D array."""
    array = np.asarray(image)
    if array.ndim != _IMAGE_NDIM:
        message = f"expected a 2D grayscale image, got shape {array.shape}"
        raise ValueError(message)
    if array.dtype.kind not in "biuf":
        message = f"expected a numeric image, got dtype {array.dtype}"
        raise ValueError(message)
    return np.ascontiguousarray(array, dtype=np.float32)


def _check_reference(reference: Reference, resolved: Mapping[str, Any]) -> None:
    """Refuse a reference fitted with different detection settings."""
    for name in DETECTION_SETTINGS:
        fitted = reference.settings.get(name)
        if fitted is not None and not math.isclose(fitted, resolved[name]):
            message = (
                f"reference was fitted with {name}={fitted} but the measurement "
                f"uses {name}={resolved[name]}; refit the reference or match settings"
            )
            raise ValueError(message)


def detect_blobs(image: npt.ArrayLike, settings: Settings | None = None) -> Blobs:
    """
    Detect signed difference-of-Gaussians blobs.

    Intensities are clipped at the image's own 0.5th and 99.5th percentiles and
    then standardised with the median and standard deviation of the clipped
    values, so the result does not depend on the input's units, offset or gain.

    Args:
        image (npt.ArrayLike):
            2D grayscale image of finite values.
        settings (Settings | None):
            Detection settings; ``grid`` and ``pseudocount`` are ignored.

    Returns:
        Blobs:
            Detected blobs in source-pixel units.
    """
    from dogscope import _native

    overrides = (settings or Settings()).overrides()
    overrides.pop("grid", None)
    overrides.pop("pseudocount", None)
    raw = _native.detect_blobs(_as_image(image), overrides)
    return Blobs(**raw)


def _measure_native(
    image: npt.ArrayLike,
    name: str,
    settings: Settings | None,
    reference: Reference | None,
    *,
    scale_columns: bool,
) -> dict[str, Any]:
    from dogscope import _native

    chosen = settings or Settings()
    pair = None
    if reference is not None:
        _check_reference(reference, chosen.resolved())
        pair = (list(reference.bright), list(reference.dark))
    return _native.measure(
        _as_image(image), name, scale_columns, pair, chosen.overrides()
    )


def measure_image(
    image: npt.ArrayLike,
    name: str = "Image",
    settings: Settings | None = None,
    reference: Reference | None = None,
    *,
    scale_columns: bool = False,
) -> dict[str, float]:
    """
    Measure the DoG feature family of one image.

    Args:
        image (npt.ArrayLike):
            2D grayscale image of finite values, any numeric dtype.
        name (str):
            Image name that ends every column name, e.g. ``"DNA"``.
        settings (Settings | None):
            Measurement settings.
        reference (Reference | None):
            Adds ``DoG_BrightBlobJS_<name>`` and ``DoG_DarkBlobJS_<name>``.
        scale_columns (bool):
            Also emit one count column per scale bin and sign.

    Returns:
        dict[str, float]:
            Ordered column name to value. Missing values are ``nan``.
    """
    result = _measure_native(
        image, name, settings, reference, scale_columns=scale_columns
    )
    return dict(result["columns"])


def measure(
    images: Mapping[str, npt.ArrayLike],
    settings: Settings | None = None,
    references: Mapping[str, Reference] | None = None,
    *,
    scale_columns: bool = False,
) -> dict[str, float]:
    """
    Measure several channels of one field of view into one feature dict.

    Args:
        images (Mapping[str, npt.ArrayLike]):
            Image name to 2D image.
        settings (Settings | None):
            Measurement settings used for every channel.
        references (Mapping[str, Reference] | None):
            Per-channel references. Channels without one get no JS columns.
        scale_columns (bool):
            Also emit per-scale count columns.

    Returns:
        dict[str, float]:
            Column name to value for every channel, in channel order.
    """
    references = references or {}
    unknown = set(references) - set(images)
    if unknown:
        message = f"references given for unknown images: {sorted(unknown)}"
        raise ValueError(message)
    columns: dict[str, float] = {}
    for name, image in images.items():
        columns.update(
            measure_image(
                image,
                name,
                settings,
                references.get(name),
                scale_columns=scale_columns,
            )
        )
    return columns


def measure_batch(
    items: Sequence[Mapping[str, npt.ArrayLike]],
    settings: Settings | None = None,
    references: Mapping[str, Reference] | None = None,
    *,
    scale_columns: bool = False,
    max_workers: int | None = None,
) -> list[dict[str, float]]:
    """
    Measure many fields of view in parallel threads.

    The native code releases the GIL, so threads scale across CPU cores.

    Args:
        items (Sequence[Mapping[str, npt.ArrayLike]]):
            One ``{image name: image}`` mapping per field of view.
        settings (Settings | None):
            Measurement settings.
        references (Mapping[str, Reference] | None):
            Per-channel references.
        scale_columns (bool):
            Also emit per-scale count columns.
        max_workers (int | None):
            Thread count; ``None`` uses Python's default.

    Returns:
        list[dict[str, float]]:
            One feature dict per item, in input order.
    """

    def one(item: Mapping[str, npt.ArrayLike]) -> dict[str, float]:
        return measure(item, settings, references, scale_columns=scale_columns)

    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        return list(pool.map(one, items))


def fit_reference(
    images: Iterable[npt.ArrayLike],
    settings: Settings | None = None,
) -> Reference:
    """
    Fit a reference scale distribution from acceptable-quality images.

    Use images from the same channel and pixel size as the ones you will
    measure, and keep them disjoint from the measured set when you intend to
    compare. Each image counts equally.

    Args:
        images (Iterable[npt.ArrayLike]):
            2D images of one channel.
        settings (Settings | None):
            Measurement settings; reuse them when measuring.

    Returns:
        Reference:
            The averaged bright and dark scale spectra.
    """
    from dogscope import _native

    chosen = settings or Settings()
    counts = []
    for image in images:
        result = _measure_native(image, "Reference", chosen, None, scale_columns=False)
        counts.append((result["bright_counts"], result["dark_counts"]))
    bright, dark, bright_images, dark_images = _native.build_reference(counts)
    return Reference(
        bright=tuple(bright),
        dark=tuple(dark),
        bright_images=bright_images,
        dark_images=dark_images,
        settings=chosen.resolved(),
    )
