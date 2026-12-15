"""Render the benchmark figures for the documentation page.

Reads the parquet results that ``benchmarks/run_benchmarks.py`` wrote and the
cached public images, and writes PNGs into ``docs/src/_static/figures/``.

    uv run --group benchmark python tools/make_figures.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.axes import Axes
from matplotlib.patches import Circle
from scipy import ndimage

from benchmarks import datasets
from dogscope import Blobs, Settings, detect_blobs

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
RESULTS = ROOT / "benchmarks/results"
FIGURES = ROOT / "docs/src/_static/figures"
IN_FOCUS = range(11, 24)  # same expert range as the focus benchmark


def _display(image: np.ndarray) -> np.ndarray:
    """Perceptually linear grayscale for plotting: 0.5-99.5th percentile clip."""
    low, high = np.percentile(image, [0.5, 99.5])
    if high <= low:
        return np.zeros_like(image, dtype=np.float32)
    return np.clip((image - low) / (high - low), 0, 1)


def _draw_detections(axis: Axes, blobs: Blobs, bright: str, dark: str) -> None:
    """Draw one circle per blob, radius 1.5 sigma, coloured by blob sign."""
    for x, y, sigma, signed in zip(
        blobs.x_px, blobs.y_px, blobs.sigma_px, blobs.response, strict=True
    ):
        axis.add_patch(
            Circle(
                (x, y),
                radius=1.5 * sigma,
                fill=False,
                linewidth=0.8,
                color=bright if signed < 0 else dark,
            )
        )


def montage() -> None:
    """One BBBC006 field out of focus and in focus, and a half-blurred BBBC018 image."""

    # the benchmarks package lives outside src/ and needs the sys.path hook set
    # at import time above, so this import stays inside the function
    from benchmarks.fetch_bbbc006 import sample_fields  # noqa: PLC0415

    field = sample_fields()[0]
    out_focus = datasets.bbbc006_planes(0, [field])[(field[0], field[1])]
    in_focus = datasets.bbbc006_planes(17, [field])[(field[0], field[1])]
    bbbc018 = next(iter(datasets.bbbc018()))[2]
    half_blurred = bbbc018.astype(np.float32).copy()
    half_blurred[:, : half_blurred.shape[1] // 2] = ndimage.gaussian_filter(
        half_blurred[:, : half_blurred.shape[1] // 2], 4.0
    )

    panels = [
        ("BBBC006, out of focus (z = 0)", out_focus),
        ("BBBC006, in focus (z = 17)", in_focus),
        ("BBBC018, clean", bbbc018),
        ("BBBC018, left half blurred (sigma 4)", half_blurred),
    ]
    figure, axes = plt.subplots(2, 2, figsize=(11, 8.5), dpi=100)
    for axis, (title, image) in zip(axes.flat, panels, strict=True):
        axis.imshow(_display(image), cmap="gray", vmin=0, vmax=1)
        axis.set_title(title, fontsize=11)
        axis.axis("off")
        blobs = detect_blobs(image, Settings())
        _draw_detections(axis, blobs, "#3aa0ff", "#ff5544")
    handles = [
        plt.Line2D([], [], color="#3aa0ff", label="bright-center blob"),
        plt.Line2D([], [], color="#ff5544", label="dark-center blob"),
    ]
    figure.legend(handles=handles, loc="lower center", ncols=2, frameon=False)
    figure.suptitle("dogscope DoG detections (default settings)", fontsize=13)
    figure.tight_layout(rect=(0, 0.03, 1, 1))
    figure.savefig(FIGURES / "dogscope_montage.png")
    plt.close(figure)


def focus_curve() -> None:
    """Per-plane mean of two focus features across the BBBC006 z-stack."""
    frame = pd.read_parquet(RESULTS / "bbbc006_by_plane.parquet")
    figure, axis = plt.subplots(figsize=(8, 4.5), dpi=130)
    axis.fill_between(
        [10.5, 23.5], 0, 1.12, color="#7aa6c2", alpha=0.25, label="in-focus planes"
    )
    axis.plot(
        frame.z,
        frame.BrightBlobMeanSigma / frame.BrightBlobMeanSigma.max(),
        color="#1f6feb",
        marker="o",
        markersize=3,
        label="DoG BrightBlobMeanSigma",
    )
    axis.plot(
        frame.z,
        frame.Baseline_LaplacianVariance / frame.Baseline_LaplacianVariance.max(),
        color="#d29922",
        marker="s",
        markersize=3,
        label="Laplacian variance (baseline)",
    )
    axis.set_xlabel("focal plane z of the BBBC006 stack")
    axis.set_ylabel("feature value, scaled to its maximum across all planes")
    axis.set_ylim(0, 1.12)
    axis.set_title("Focus signal across the BBBC006 z-stack (mean of 32 fields)")
    axis.legend(frameon=False, fontsize=9)
    figure.tight_layout()
    figure.savefig(FIGURES / "focus_curve.png")
    plt.close(figure)


def degradation_bars() -> None:
    """Laplacian variance against the best DoG feature per dataset and degradation."""
    table = pd.read_parquet(RESULTS / "degradation_summary.parquet")
    means = table.groupby(["dataset", "degradation", "feature"]).separation_auc.mean()
    rows = []
    for (dataset, degradation), group in means.groupby(level=[0, 1]):
        per_feature = group.droplevel([0, 1])
        rows.append(
            {
                "label": f"{dataset}\n{degradation}",
                "Laplacian variance": per_feature["Baseline_LaplacianVariance"],
                "best DoG feature": per_feature.drop(
                    index=[k for k in per_feature.index if k.startswith("Baseline_")]
                ).max(),
            }
        )
    frame = pd.DataFrame(rows)
    positions = np.arange(len(frame))
    figure, axis = plt.subplots(figsize=(11, 3.6), dpi=130)
    axis.bar(
        positions - 0.2,
        frame["Laplacian variance"],
        0.38,
        label="Laplacian variance",
        color="#d29922",
    )
    axis.bar(
        positions + 0.2,
        frame["best DoG feature"],
        0.38,
        label="best DoG feature (post hoc)",
        color="#1f6feb",
    )
    axis.axhline(
        0.5, color="gray", linewidth=0.8, linestyle="--", label="no separation"
    )
    axis.set_xticks(positions, frame.label, fontsize=7)
    axis.set_ylabel("direction-free AUC")
    axis.set_ylim(0, 1.05)
    axis.set_title("Detecting synthetic image degradation (mean over channels)")
    axis.legend(frameon=False, fontsize=9, ncols=3)
    figure.tight_layout()
    figure.savefig(FIGURES / "degradation_bars.png")
    plt.close(figure)


def main() -> None:
    FIGURES.mkdir(parents=True, exist_ok=True)
    montage()
    focus_curve()
    degradation_bars()
    print(f"wrote figures to {FIGURES}")


if __name__ == "__main__":
    main()
