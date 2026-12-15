"""
Benchmarks for dogscope on public data only.

    uv run --group benchmark python benchmarks/run_benchmarks.py all

Subcommands: ``focus`` (BBBC006), ``degrade`` (BBBC018 + RODARE 3001),
``timing``. Results land in ``benchmarks/results/`` as CSV and Markdown.

Questions asked, in plain terms:

* **focus** -- BBBC006 has an expert-labelled z-stack (planes 11-23 are in
  focus). Do the DoG features tell in-focus from out-of-focus fields, and do
  they do so within a single field of view, where cell density is held fixed?
* **degrade** -- BBBC018 and RODARE 3001 are in-focus, good-quality images. If we
  blur them, add noise, blur half the field, or clip the intensities, how well
  does each feature separate degraded from clean copies of the same image?
* **timing** -- how fast is the Rust core, and how does it compare to the
  NumPy/SciPy reference implementation used for parity tests?
"""

from __future__ import annotations

import argparse
import itertools
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import ndimage, stats

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT), str(ROOT.parent)]

import datasets  # noqa: E402
import fetch_bbbc006  # noqa: E402

import dogscope as d  # noqa: E402
from tests import reference_impl  # noqa: E402

RESULTS = ROOT / "results"
IN_FOCUS = range(11, 24)  # expert ground truth: planes 11-23
OPTIMAL = 16
FEATURES = [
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
BASELINES = ["Baseline_LaplacianVariance", "Baseline_NormalizedVariance"]


# ------------------------------------------------------------------ metrics
def auc(positive: np.ndarray, negative: np.ndarray) -> float:
    """P(positive > negative) with ties counted half; NaNs are dropped."""
    positive = np.asarray(positive, dtype=float)
    negative = np.asarray(negative, dtype=float)
    positive, negative = positive[~np.isnan(positive)], negative[~np.isnan(negative)]
    if len(positive) == 0 or len(negative) == 0:
        return float("nan")
    ranks = stats.rankdata(np.concatenate([positive, negative]))
    u = ranks[: len(positive)].sum() - len(positive) * (len(positive) + 1) / 2
    return float(u / (len(positive) * len(negative)))


def separation(a: np.ndarray, b: np.ndarray) -> float:
    """Direction-free AUC in [0.5, 1]: how well one feature separates two groups."""
    value = auc(a, b)
    return float("nan") if np.isnan(value) else max(value, 1 - value)


def baselines(image: np.ndarray) -> dict[str, float]:
    """Two standard focus scores for comparison; both scale-free in intensity."""
    image = image.astype(np.float64)
    mean = image.mean()
    laplacian = ndimage.laplace(image)
    return {
        "Baseline_LaplacianVariance": float(laplacian.var() / mean**2),
        "Baseline_NormalizedVariance": float(image.var() / mean**2),
    }


def strip(columns: dict[str, float]) -> dict[str, float]:
    """``DoG_<Measure>_X`` -> ``<Measure>``."""
    return {k.removeprefix("DoG_").removesuffix("_X"): v for k, v in columns.items()}


def features(image: np.ndarray, settings: d.Settings | None = None) -> dict[str, float]:
    return strip(d.measure_image(image, "X", settings))


# -------------------------------------------------------------------- focus
def focus(settings: d.Settings | None = None) -> str:
    fields = fetch_bbbc006.sample_fields()
    counts = {(w, s): n for w, s, n in fields}
    rows = []
    for z in range(34):
        for (well, site), image in datasets.bbbc006_planes(z, fields).items():
            rows.append(
                {
                    "well": well,
                    "site": site,
                    "z": z,
                    "in_focus": z in IN_FOCUS,
                    "nuclei_count_z16": counts[(well, site)],
                    **features(image, settings),
                    **baselines(image),
                }
            )
    table = pd.DataFrame(rows)
    table["field"] = table["well"] + "_s" + table["site"].astype(str)
    RESULTS.mkdir(exist_ok=True)
    table.to_parquet(RESULTS / "bbbc006_focus_features.parquet", index=False)

    # JS columns: reference fitted on even-numbered fields near best focus,
    # scored on the odd-numbered fields, so the two sets never overlap.
    field_names = sorted(table["field"].unique())
    train, test = field_names[0::2], field_names[1::2]
    train_fields = [f for f in fields if f"{f[0]}_s{f[1]}" in train]
    test_fields = [f for f in fields if f"{f[0]}_s{f[1]}" in test]
    reference_images = [
        image
        for z in range(14, 19)
        for image in datasets.bbbc006_planes(z, train_fields).values()
    ]
    reference = d.fit_reference(reference_images, settings)
    js_rows = []
    for z in range(34):
        for (well, site), image in datasets.bbbc006_planes(z, test_fields).items():
            columns = d.measure_image(image, "X", settings, reference)
            js_rows.append(
                {
                    "field": f"{well}_s{site}",
                    "z": z,
                    "BrightBlobJS": columns["DoG_BrightBlobJS_X"],
                    "DarkBlobJS": columns["DoG_DarkBlobJS_X"],
                }
            )
    js = pd.DataFrame(js_rows)
    js["in_focus"] = js["z"].isin(IN_FOCUS)
    js.to_parquet(RESULTS / "bbbc006_focus_js.parquet", index=False)

    names = [*FEATURES, *BASELINES]
    summary = []
    for name in names:
        pooled = separation(
            table.loc[table.in_focus, name], table.loc[~table.in_focus, name]
        )
        per_field = [
            separation(g.loc[g.in_focus, name], g.loc[~g.in_focus, name])
            for _, g in table.groupby("field")
        ]
        sign = auc(table.loc[table.in_focus, name], table.loc[~table.in_focus, name])
        rho = stats.spearmanr(
            (table["z"] - OPTIMAL).abs(), table[name], nan_policy="omit"
        ).statistic
        summary.append(
            {
                "feature": name,
                "higher_when_in_focus": bool(sign > 0.5),
                "pooled_auc": pooled,
                "within_field_auc_mean": float(np.nanmean(per_field)),
                "within_field_auc_min": float(np.nanmin(per_field)),
                "spearman_vs_abs_z_offset": float(rho),
            }
        )
    for name in ("BrightBlobJS", "DarkBlobJS"):
        # JS is a distance: it should be *lower* in focus, so score out-of-focus > in.
        pooled = auc(js.loc[~js.in_focus, name], js.loc[js.in_focus, name])
        per_field = [
            auc(g.loc[~g.in_focus, name], g.loc[g.in_focus, name])
            for _, g in js.groupby("field")
        ]
        summary.append(
            {
                "feature": f"{name} (held-out fields)",
                "higher_when_in_focus": False,
                "pooled_auc": pooled,
                "within_field_auc_mean": float(np.nanmean(per_field)),
                "within_field_auc_min": float(np.nanmin(per_field)),
                "spearman_vs_abs_z_offset": float(
                    stats.spearmanr(
                        (js["z"] - OPTIMAL).abs(), js[name], nan_policy="omit"
                    ).statistic
                ),
            }
        )
    frame = pd.DataFrame(summary)
    frame.to_parquet(RESULTS / "bbbc006_focus_summary.parquet", index=False)
    per_plane = table.groupby("z")[names].mean().reset_index()
    per_plane.to_parquet(RESULTS / "bbbc006_by_plane.parquet", index=False)

    at_best = table[table.z == OPTIMAL]
    count_rho = stats.spearmanr(
        at_best["nuclei_count_z16"], at_best["BrightBlobCount"]
    ).statistic
    return (
        f"## BBBC006 focus ({len(field_names)} fields x 34 planes, "
        f"{len(table)} images)\n\n"
        "AUC is direction-free (0.5 = no separation, 1 = perfect) for in-focus "
        "(z 11-23) vs out-of-focus. *Within-field* compares planes of the same "
        "field; the JS rows use a reference fitted on other fields and are "
        "oriented so that a larger distance means out of focus.\n\n"
        + frame.round(3).to_markdown(index=False)
        + f"\n\nSpearman(BrightBlobCount, dataset nucleus count) at z=16: "
        f"{count_rho:.3f} over {len(at_best)} fields.\n"
    )


# ------------------------------------------------------------------ degrade
def degradations(rng: np.random.Generator) -> dict:
    """Synthetic degradations applied to the clean benchmark images.

    ``half_field_blur_s4`` blurs the left half of the field with a fixed sigma
    of 4, the strongest blur level, so that every dataset gets the same
    partial-focus case. It mimics a field that is out of focus on one side, as
    happens near the edges of a well, and tests whether a whole-image feature
    notices defocus that a global sharpness number can average away. The sigma
    is hard-coded to keep the degradation comparable across datasets.
    ``clipped_p99`` flattens every pixel above the image's own 99th percentile,
    a mild saturation model.
    """

    def blur(sigma: float):  # noqa: ANN202
        return lambda im: ndimage.gaussian_filter(im.astype(np.float32), sigma)

    def noise(factor: float):  # noqa: ANN202
        return lambda im: (
            im + rng.normal(0, factor * im.std(), im.shape).astype(np.float32)
        )

    def half_blur(im: np.ndarray) -> np.ndarray:
        out = im.astype(np.float32).copy()
        out[:, : im.shape[1] // 2] = ndimage.gaussian_filter(
            out[:, : im.shape[1] // 2], 4.0
        )
        return out

    def clip(im: np.ndarray) -> np.ndarray:
        return np.minimum(im, np.percentile(im, 99)).astype(np.float32)

    return {
        "blur_s1": blur(1.0),
        "blur_s2": blur(2.0),
        "blur_s4": blur(4.0),
        "noise_x0.5": noise(0.5),
        "noise_x1": noise(1.0),
        "half_field_blur_s4": half_blur,
        "clipped_p99": clip,
    }


def degrade(settings: d.Settings | None = None) -> str:
    rng = np.random.default_rng(7)
    ops = degradations(rng)
    sources = {
        "BBBC018": [
            (f"{well}-{channel}", channel, image)
            for well, channel, image in datasets.bbbc018()
        ],
        "RODARE3001": [
            (f"{stem}-{channel}", channel, image)
            for stem, channel, image in itertools.islice(datasets.rodare_test(), 320)
        ],
    }

    def measured(image: np.ndarray, reference: d.Reference) -> dict[str, float]:
        columns = strip(d.measure_image(image, "X", settings, reference))
        return {**columns, **baselines(image)}

    records = []
    for dataset, items in sources.items():
        for channel in sorted({c for _, c, _ in items}):
            chan = [(k, im) for k, c, im in items if c == channel]
            train, test = chan[0::2], chan[1::2]  # disjoint reference / evaluation
            reference = d.fit_reference([im for _, im in train], settings)
            clean = []
            degraded: dict[str, list[dict[str, float]]] = {op: [] for op in ops}
            for _, image in test:
                clean.append(measured(image, reference))
                for op, fn in ops.items():
                    degraded[op].append(
                        measured(fn(image.astype(np.float32)), reference)
                    )
            clean_df = pd.DataFrame(clean)
            for op, rows in degraded.items():
                df = pd.DataFrame(rows)
                for name in df.columns:
                    paired = (df[name] - clean_df[name]).dropna()
                    records.append(
                        {
                            "dataset": dataset,
                            "channel": channel,
                            "degradation": op,
                            "feature": name,
                            "n": len(df),
                            "separation_auc": separation(clean_df[name], df[name]),
                            "paired_direction_consistency": float(
                                max((paired > 0).mean(), (paired < 0).mean())
                            )
                            if len(paired)
                            else float("nan"),
                            "median_clean": float(clean_df[name].median()),
                            "median_degraded": float(df[name].median()),
                        }
                    )
    table = pd.DataFrame(records)
    table.to_parquet(RESULTS / "degradation_summary.parquet", index=False)

    lines = ["## Degradation of in-focus images (BBBC018, RODARE 3001)\n"]
    lines.append(
        "Direction-free AUC of clean vs degraded copies of the same held-out "
        "images (mean over channels). JS columns use a reference fitted on "
        "disjoint images of the same channel.\n"
    )
    for dataset in sources:
        grid = (
            table[table.dataset == dataset]
            .pivot_table(
                index="feature", columns="degradation", values="separation_auc"
            )
            .round(2)
        )
        lines.append(f"### {dataset}\n\n{grid.to_markdown()}\n")
    return "\n".join(lines)


# ------------------------------------------------------------------- timing
def timing(settings: d.Settings | None = None) -> str:
    settings = settings or d.Settings()
    images = {
        "BBBC018 512x512": next(iter(datasets.bbbc018()))[2],
        "RODARE 520x696": next(iter(datasets.rodare_test()))[2],
        "BBBC006 520x696 16-bit": next(
            iter(
                datasets.bbbc006_planes(16, fetch_bbbc006.sample_fields()[:1]).values()
            )
        ),
    }
    rows = []
    pool = 1.0 if settings.pool is None else settings.pool

    for label, image in images.items():
        d.measure_image(image, settings=settings)  # warm up
        runs = []
        for _ in range(20):
            start = time.perf_counter()
            d.measure_image(image, settings=settings)
            runs.append(time.perf_counter() - start)
        reference_runs = []
        # forward the non-None detection overrides so both sides detect
        # identically; grid and pseudocount do not change detections
        overrides: dict[str, float | int] = settings.overrides()
        for _ in range(3):
            start = time.perf_counter()
            reference_impl.detect(
                image.astype(np.float32),
                pool=float(overrides.get("pool", 1.0)),
                sigma=float(overrides.get("sigma", 1.6)),
                octaves=int(overrides.get("octaves", 4)),
                scales=int(overrides.get("scales", 3)),
                threshold=float(overrides.get("threshold", 0.05)),
                edge_ratio=float(overrides.get("edge_ratio", 10.0)),
            )
            reference_runs.append(time.perf_counter() - start)
        rows.append(
            {
                "image": label,
                "rust_ms_median": 1000 * float(np.median(runs)),
                "scipy_reference_ms_median": 1000 * float(np.median(reference_runs)),
                "speedup": float(np.median(reference_runs) / np.median(runs)),
            }
        )
    batch = [{"X": images["RODARE 520x696"]}] * 64
    start = time.perf_counter()
    d.measure_batch(batch, settings=settings, max_workers=1)
    one = time.perf_counter() - start
    start = time.perf_counter()
    d.measure_batch(batch, settings=settings)
    many = time.perf_counter() - start
    table = pd.DataFrame(rows)
    table.to_parquet(RESULTS / "timing.parquet", index=False)
    return (
        f"## Timing (single image, pool={pool:g})\n\n"
        + table.round(2).to_markdown(index=False)
        + f"\n\n64 images with 1 thread: {one:.2f} s; default thread pool: "
        f"{many:.2f} s ({one / many:.1f}x).\n"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("which", choices=["focus", "degrade", "timing", "all"])
    parser.add_argument(
        "--pool", type=float, default=None, help="area-pooling factor to benchmark"
    )
    args = parser.parse_args()
    which = args.which
    global RESULTS  # noqa: PLW0603
    if args.pool is not None:
        RESULTS = RESULTS / f"pool{args.pool:g}"
    RESULTS.mkdir(parents=True, exist_ok=True)
    settings = d.Settings(pool=args.pool)
    sections = []
    for name, fn in (("focus", focus), ("degrade", degrade), ("timing", timing)):
        if which in (name, "all"):
            sections.append(fn(settings))
            sys.stdout.write(sections[-1] + "\n")
            (RESULTS / f"{name}.md").write_text(sections[-1])
    if which == "all":
        (RESULTS / "summary.md").write_text("\n".join(sections))


if __name__ == "__main__":
    main()
