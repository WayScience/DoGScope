"""
CLI for dogscope.

Images are read from ``.npy`` files, or from TIFF/PNG-like files when the
optional ``tifffile`` package is installed (``pip install dogscope[io]``).
"""

from __future__ import annotations

import glob
import json
import math
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any

import fire
import numpy as np
import pandas as pd

from dogscope.api import Reference, Settings, fit_reference, measure_image

if TYPE_CHECKING:
    from collections.abc import Sequence

    import numpy.typing as npt


def read_image(path: str | Path) -> npt.NDArray[Any]:
    """
    Read a 2D grayscale image from ``.npy`` or, with ``tifffile``, ``.tif``.

    Args:
        path (str | Path):
            Image file.

    Returns:
        npt.NDArray[Any]:
            The 2D pixel array.
    """
    path = Path(path)
    if path.suffix == ".npy":
        return np.load(path)
    try:
        # the io extra is optional; keep this import lazy by design
        import tifffile  # noqa: PLC0415
    except ImportError as error:
        message = (
            f"reading {path.suffix or 'this'} images needs tifffile: "
            "pip install 'dogscope[io]' (or pass .npy files)"
        )
        raise SystemExit(message) from error
    return tifffile.imread(path)


def _expand(images: str | Sequence[str]) -> list[str]:
    """
    Turn a glob, a comma list, or a sequence of paths into sorted paths.

    Raises:
        SystemExit: When no image was given, so a command stops before it
            creates or truncates its output file.
    """
    patterns = images.split(",") if isinstance(images, str) else list(images)
    paths: list[str] = []
    for pattern in patterns:
        if not str(pattern).strip():
            continue
        matches = sorted(glob.glob(str(pattern)))
        paths.extend(matches or [str(pattern)])
    if not paths:
        message = "no input images were given"
        raise SystemExit(message)
    return paths


def _finite(value: float) -> float | None:
    return None if isinstance(value, float) and not math.isfinite(value) else value


class DoGScopeCLI:
    """DoG blob quality features as per-image table columns."""

    def measure(  # noqa: PLR0913, PLR0917
        self,
        image: str,
        name: str = "Image",
        reference: str | None = None,
        scale_columns: bool = False,
        pool: float | None = None,
        sigma: float | None = None,
        octaves: int | None = None,
        scales: int | None = None,
        threshold: float | None = None,
        edge_ratio: float | None = None,
        grid: int | None = None,
        pseudocount: float | None = None,
    ) -> None:
        """
        Print the feature family of one image as JSON (NaN becomes null).

        Args:
            image (str):
                Image file (.npy, or .tif with tifffile installed).
            name (str):
                Image name that ends each column. Defaults to Image.
            reference (str | None):
                Reference JSON from fit_reference; adds the JS columns.
            scale_columns (bool):
                Also print per-scale counts.
            pool, sigma, octaves, scales, threshold, edge_ratio, grid, pseudocount:
                Measurement settings; see dogscope.Settings.
        """
        settings = Settings(
            pool, sigma, octaves, scales, threshold, edge_ratio, grid, pseudocount
        )
        columns = measure_image(
            read_image(image),
            name,
            settings,
            Reference.load(reference) if reference else None,
            scale_columns=scale_columns,
        )
        json.dump({k: _finite(v) for k, v in columns.items()}, sys.stdout, indent=2)
        sys.stdout.write("\n")

    def fit_reference(  # noqa: PLR0913, PLR0917  # fire cli methods take many args
        self,
        images: str | Sequence[str],
        output: str,
        pool: float | None = None,
        sigma: float | None = None,
        octaves: int | None = None,
        scales: int | None = None,
        threshold: float | None = None,
        edge_ratio: float | None = None,
    ) -> None:
        """
        Fit a reference scale distribution from good images and save it as JSON.

        Args:
            images (str | Sequence[str]):
                A glob, or comma-separated image paths, of one channel.
            output (str):
                Destination JSON file.
            pool, sigma, octaves, scales, threshold, edge_ratio:
                Detection settings; use the same ones when measuring.
        """
        settings = Settings(pool, sigma, octaves, scales, threshold, edge_ratio)
        paths = _expand(images)
        fitted = fit_reference((read_image(p) for p in paths), settings)
        fitted.save(output)
        sys.stdout.write(
            f"wrote {output} from {len(paths)} images "
            f"({fitted.bright_images} bright, {fitted.dark_images} dark)\n"
        )

    def table(  # noqa: PLR0913, PLR0917  # fire cli methods take many args
        self,
        images: str | Sequence[str],
        output: str,
        name: str = "Image",
        reference: str | None = None,
        scale_columns: bool = False,
        output_format: str = "parquet",
        pool: float | None = None,
        sigma: float | None = None,
        octaves: int | None = None,
        scales: int | None = None,
        threshold: float | None = None,
        edge_ratio: float | None = None,
        grid: int | None = None,
        pseudocount: float | None = None,
    ) -> None:
        """
        Write a table with one row per image.

        Args:
            images (str | Sequence[str]):
                A glob, or comma-separated image paths.
            output (str):
                Destination file. Columns: ImageNumber, FileName_<name>, then
                DoG_*. Missing values are written as NaN.
            name (str):
                Image name. Defaults to Image.
            reference (str | None):
                Reference JSON from fit_reference.
            scale_columns (bool):
                Also write per-scale counts.
            output_format (str):
                ``parquet`` (default, needs the ``pyarrow`` package) or ``csv``.
            pool, sigma, octaves, scales, threshold, edge_ratio, grid, pseudocount:
                Measurement settings; see dogscope.Settings.
        """
        settings = Settings(
            pool, sigma, octaves, scales, threshold, edge_ratio, grid, pseudocount
        )
        if output_format not in {"parquet", "csv"}:
            message = f"output_format must be parquet or csv, got {output_format!r}"
            raise SystemExit(message)
        loaded = Reference.load(reference) if reference else None
        paths = _expand(images)
        rows = []
        for number, path in enumerate(paths, start=1):
            try:
                columns = measure_image(
                    read_image(path),
                    name,
                    settings,
                    loaded,
                    scale_columns=scale_columns,
                )
            except ValueError as error:
                message = f"{path}: {error}"
                raise SystemExit(message) from error
            rows.append(
                {
                    "ImageNumber": number,
                    f"FileName_{name}": Path(path).name,
                    **columns,
                }
            )
        frame = pd.DataFrame(rows)
        if output_format == "parquet":
            frame.to_parquet(output, index=False)
        else:
            frame.to_csv(output, index=False)
        sys.stdout.write(f"wrote {len(rows)} rows to {output}\n")


def trigger() -> None:
    """
    Trigger the CLI to run.
    """
    fire.Fire(DoGScopeCLI)
