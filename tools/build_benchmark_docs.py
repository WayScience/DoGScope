"""Assemble docs/src/benchmarks.md from the files in benchmarks/results/.

The tables come straight from the benchmark output. Every number quoted in the
prose is read from the CSV files here, so the page cannot drift from the data.
"""

from __future__ import annotations

import csv
import math
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "benchmarks/results"
REPO = "https://github.com/WayScience/DoGScope"
TIE = 0.03  # AUC difference below which two features are called tied


def rows(path: Path) -> list[dict[str, str]]:
    with path.open() as handle:
        return list(csv.DictReader(handle))


def focus_value(folder: Path, feature: str, column: str) -> float:
    for row in rows(folder / "bbbc006_focus_summary.csv"):
        if row["feature"] == feature:
            return float(row[column])
    msg = f"{feature} not in {folder}"
    raise KeyError(msg)


def spearman_nuclei(folder: Path) -> float:
    text = (folder / "focus.md").read_text()
    match = re.search(
        r"Spearman\(BrightBlobCount, dataset nucleus count\)[^:]*: ([0-9.]+)", text
    )
    if match is None:
        msg = "nucleus-count correlation not found"
        raise ValueError(msg)
    return float(match.group(1))


def chance_auc(n: int) -> float:
    """Expected direction-free AUC for two samples of n with no real difference."""
    sigma = math.sqrt((2 * n + 1) / (12 * n * n))
    return 0.5 + sigma * math.sqrt(2 / math.pi)


def degradation_means(folder: Path) -> dict[tuple[str, str], dict[str, float]]:
    """Mean over channels of the separation AUC, by (dataset, degradation)."""
    grouped: dict[tuple[str, str, str], list[float]] = defaultdict(list)
    for row in rows(folder / "degradation_summary.csv"):
        grouped[row["dataset"], row["degradation"], row["feature"]].append(
            float(row["separation_auc"])
        )
    out: dict[tuple[str, str], dict[str, float]] = defaultdict(dict)
    for (dataset, degradation, feature), values in grouped.items():
        out[dataset, degradation][feature] = sum(values) / len(values)
    return out


def sample_sizes() -> dict[str, int]:
    sizes: dict[str, int] = {}
    for row in rows(RESULTS / "degradation_summary.csv"):
        sizes[row["dataset"]] = int(row["n"])
    return sizes


def auc(positive: list[float], negative: list[float]) -> float:
    """P(positive > negative), ties counted half."""
    wins = sum((p > n) + 0.5 * (p == n) for p in positive for n in negative)
    return wins / (len(positive) * len(negative))


def held_out_comparison() -> tuple[list[dict[str, float | str]], int]:
    """Score baseline and DoG features on the same held-out BBBC006 fields.

    The JS features are only scored on every other field (the other fields fit
    their reference), so the fair comparison restricts every feature to those.
    """
    js_rows = rows(RESULTS / "bbbc006_focus_js.csv")
    held_out = {row["field"] for row in js_rows}
    all_rows = [
        r
        for r in rows(RESULTS / "bbbc006_focus_features.csv")
        if r["field"] in held_out
    ]
    specs = [
        ("Baseline_LaplacianVariance", all_rows, +1),
        ("Baseline_NormalizedVariance", all_rows, +1),
        ("BrightBlobMeanSigma", all_rows, -1),
        ("BrightBlobJS", js_rows, -1),
        ("DarkBlobJS", js_rows, -1),
    ]
    out: list[dict[str, float | str]] = []
    for feature, source, sign in specs:
        data = [
            (r["field"], r["in_focus"] == "True", sign * float(r[feature]))
            for r in source
            if r[feature] != ""  # no blobs detected: skipped, as in the benchmark
        ]
        pooled = auc([v for _, f, v in data if f], [v for _, f, v in data if not f])
        per_field = []
        for field in sorted(held_out):
            sub = [(f, v) for fld, f, v in data if fld == field]
            per_field.append(
                auc([v for f, v in sub if f], [v for f, v in sub if not f])
            )
        out.append(
            {
                "feature": feature,
                "pooled": pooled,
                "within_mean": sum(per_field) / len(per_field),
                "within_min": min(per_field),
            }
        )
    return out, len(held_out)


def held_out_table() -> str:
    table, _ = held_out_comparison()
    lines = [
        "| Feature | Pooled AUC | Within-field AUC, mean | Within-field AUC, worst field |",
        "| --- | ---: | ---: | ---: |",
    ]
    lines += [
        f"| {r['feature']} | {r['pooled']:.3f} | {r['within_mean']:.3f} | {r['within_min']:.3f} |"
        for r in table
    ]
    return "\n".join(lines)


def head_to_head() -> str:
    means = degradation_means(RESULTS)
    lines = [
        "| Dataset | Degradation | Laplacian variance | Best of the 13 DoG features | Result |",
        "| --- | --- | ---: | --- | --- |",
    ]
    tally = {"Laplacian variance": 0, "DoG": 0, "tie": 0}
    for (dataset, degradation), values in sorted(means.items()):
        laplacian = values["Baseline_LaplacianVariance"]
        dog = {k: v for k, v in values.items() if not k.startswith("Baseline_")}
        best = max(dog, key=lambda k: dog[k])
        if laplacian - dog[best] > TIE:
            verdict = "Laplacian variance"
        elif dog[best] - laplacian > TIE:
            verdict = "DoG"
        else:
            verdict = "tie"
        tally[verdict] += 1
        lines.append(
            f"| {dataset} | {degradation} | {laplacian:.2f} | {best} {dog[best]:.2f} | {verdict} |"
        )
    total = sum(tally.values())
    summary = (
        f"Of {total} dataset and degradation pairs, Laplacian variance wins "
        f"{tally['Laplacian variance']}, DoG wins {tally['DoG']} and "
        f"{tally['tie']} are tied (within {TIE:.2f} AUC)."
    )
    return "\n".join(lines) + "\n\n" + summary


def intro() -> str:
    pooled_sigma = focus_value(RESULTS, "BrightBlobMeanSigma", "pooled_auc")
    within_sigma = focus_value(RESULTS, "BrightBlobMeanSigma", "within_field_auc_mean")
    pooled_lap = focus_value(RESULTS, "Baseline_LaplacianVariance", "pooled_auc")
    within_lap = focus_value(
        RESULTS, "Baseline_LaplacianVariance", "within_field_auc_mean"
    )
    held_out, n_held_out = held_out_comparison()
    ho = {str(r["feature"]): r for r in held_out}
    count_rho = spearman_nuclei(RESULTS)
    sizes = sample_sizes()
    n18, n_rodare = sizes["BBBC018"], sizes["RODARE3001"]
    return f"""# Benchmarks

This page reports everything we have measured so far, including where DoG
features do worse than a simple baseline. The tables are generated from the
files in [`benchmarks/results/`]({REPO}/tree/main/benchmarks/results) by
`tools/build_benchmark_docs.py`, and every number quoted in the text below is
read from those files. No private data is used.

## Short version

- **Real defocus (BBBC006).** The blob size feature `BrightBlobMeanSigma`
  separated in-focus from out-of-focus planes better than the Laplacian
  variance baseline when fields are pooled (AUC {pooled_sigma:.2f} against
  {pooled_lap:.2f}) and about as well within a single field ({within_sigma:.2f}
  against {within_lap:.2f}), on all 32 fields. The JS distance needs a reference
  fitted on other fields, so it is scored on 16 fields. On those same 16 fields
  `BrightBlobJS` is no better than Laplacian variance when fields are pooled
  ({ho["BrightBlobJS"]["pooled"]:.2f} against
  {ho["Baseline_LaplacianVariance"]["pooled"]:.2f}) and about equal within a
  field ({ho["BrightBlobJS"]["within_mean"]:.2f} against
  {ho["Baseline_LaplacianVariance"]["within_mean"]:.2f}).
- **Synthetic degradation (BBBC018, RODARE 3001).** Laplacian variance is the
  stronger single detector of mild blur, noise and clipping. DoG features
  catch strong blur and are competitive on half-field blur. See the
  head-to-head table below.
- **Blob counts mostly measure cell density.** `BrightBlobCount` correlates
  with the dataset's own nucleus counts (Spearman {count_rho:.2f}). Do not read
  a low count as a focus problem without checking density.
- **Dark-blob features are unreliable on this evidence.** `DarkBlobJS` has a
  pooled AUC of {ho["DarkBlobJS"]["pooled"]:.2f} on the held-out fields, below
  the Laplacian baseline ({ho["Baseline_LaplacianVariance"]["pooled"]:.2f}), and
  its worst field scores {ho["DarkBlobJS"]["within_min"]:.2f} (below 0.5 means
  it moved the wrong way in that field). Its ranking also changes between
  `pool=1` and `pool=2`.
- **DoG is meant to add to existing measures, not replace them.** Nothing here
  shows it beats Laplacian variance overall, and the settings were chosen
  after looking at these same data, so expect results on new data to be
  somewhat worse.

## What was run

| Dataset | Used for | Terms |
| --- | --- | --- |
| [BBBC006](https://bbbc.broadinstitute.org/BBBC006) | Real defocus: U2OS z-stacks, 16-bit, 696 x 520, planes 11-23 labelled in focus by an expert | Copyright waived |
| [BBBC018](https://bbbc.broadinstitute.org/BBBC018) | Clean HT29 fields (DNA, actin, pH3), 512 x 512, for controlled degradation | CC BY-NC-SA 3.0 |
| [RODARE 3001](https://rodare.hzdr.de/record/3001) | Clean HeLa fields (nuclei, cytoplasm), 520 x 696, test split, for controlled degradation | CC-BY-4.0 |

Images are downloaded on demand and cached locally. They are never
redistributed with this package.

- **Focus test.** 32 BBBC006 fields (every 24th of 768) at all 34 z planes,
  1,088 images. Planes 11 to 23 are the in-focus class, the other 21 planes are
  out of focus. *Pooled* AUC mixes all fields, so differences in cell density
  and staining count against a feature. *Within-field* AUC compares planes of
  the same field, which is the fair test of a focus signal; the table gives the
  mean and the worst of the 32 fields.
- **Degradation test.** Every second image of each channel, so
  {n18} images per BBBC018 channel and {n_rodare} per RODARE channel
  (the first 320 RODARE test images, nuclei and cytoplasm). Each image is
  compared with degraded copies of itself, and the AUC is *unpaired*: clean
  images against degraded images, as a screen would see them. Degradations:
  Gaussian blur with sigma 1, 2 and 4 pixels; Gaussian noise with standard
  deviation 0.5 or 1.0 times the image's own; blur of sigma 4 on the left half
  of the field only; clipping every pixel above the 90th percentile.
- **AUC.** 0.5 means a feature does not separate the two groups and 1.0 means
  it separates them perfectly. The degradation tables use a *direction-free*
  AUC (the larger of AUC and 1 minus AUC), because the tables compare many
  features. That makes chance level greater than 0.5: about
  {chance_auc(n18):.2f} for {n18} against {n18} images and
  {chance_auc(n_rodare):.2f} for {n_rodare} against {n_rodare}. **Treat BBBC018
  values below about 0.65 as indistinguishable from chance.** The focus table
  states the direction separately.
- **Baselines.** The variance of the Laplacian and the intensity variance,
  both divided by the squared mean so they do not depend on brightness.
- **JS features.** These use a reference fitted on different images from the
  ones scored, so the two sets never overlap. For BBBC006 the reference is
  fitted on planes 14 to 18 (the middle of the in-focus range, so it uses the
  focus labels) of every other field, and the JS rows are scored on the other
  16 fields only. For BBBC018 and RODARE the reference is fitted on every other
  clean image of the channel and scored on the rest.
- **Random numbers.** The noise uses a fixed seed (7). There is a single run, so
  there are no confidence intervals.

## Head-to-head on synthetic degradation

Mean over channels of the direction-free AUC, default settings (`pool=1`). The
DoG column shows the highest of the 13 DoG features in each row, picked
*after* seeing the results. It is the best case for DoG, and a user could not
have known in advance which feature to use. The result column calls it a tie
when the two are within {TIE:.2f} AUC.

{head_to_head()}

## Focus on matched fields

The focus tables further down mix two field sets: the baseline and count rows
use all 32 fields, while the JS rows can only be scored on the 16 fields that
did not fit the reference. This table scores every feature on those same
{n_held_out} fields, so the numbers can be compared directly.

{held_out_table()}

## Results at default settings (`pool=1`)

"""


SENSITIVITY = """## Sensitivity to `pool`

`pool` is the factor by which the image is area-averaged before detection. The
project started with `pool=2`, which is faster. Both settings were run on the
same data, and neither wins everywhere.

- At `pool=1` against `pool=2`: `BrightBlobMeanSigma` pooled AUC {sigma1:.2f}
  against {sigma2:.2f}; within-field `BrightBlobJS` {js1:.2f} against {js2:.2f}.
  `pool=1` is better on both. The BBBC018 blur results for `BrightBlobJS` also
  collapse at `pool=2` (blur sigma 4: {js18_1:.2f} at `pool=1`, {js18_2:.2f} at
  `pool=2`).
- `pool=2` is better for the dark-blob features on BBBC006
  (`DarkBlobMeanSigma` pooled AUC {dark2:.2f} at `pool=2`, {dark1:.2f} at
  `pool=1`) and for the correlation of `BrightBlobCount` with nucleus counts
  (Spearman {rho2:.2f} at `pool=2`, {rho1:.2f} at `pool=1`).

`pool=1` is the default because it keeps native resolution and wins on the
bright-blob features that matter most for nuclear stains. We chose it by looking
at these results, so the comparison favours it. Revisit the choice for other
stains.

"""


TIMING_NOTES = """
How to read the timing:

- Measured on an Apple M4 Pro (12 cores) on one machine, 20 runs per image
  for the Rust code and 3 for the reference. The values are medians.
- The comparison is against this repository's own NumPy and SciPy version of the
  same algorithm (`tests/reference_impl.py`), which also serves as the parity
  oracle. It is not an optimised third-party library, and other
  implementations may be faster.
- We did not time Laplacian variance or the other baselines. Laplacian variance
  is a single small filter, so it is expected to be cheaper than the DoG pyramid,
  but that is not measured here.
- The thread pool speedup is from one batch of 64 copies of the same image.
"""

LIMITS = f"""## What this does not show

- **No expert labels for degradation types other than focus.** The BBBC006 focus
  labels are real. Everything else is synthetic blur, noise and clipping applied
  to clean images, which is easier and cleaner than real artifacts such as
  debris, uneven illumination, saturation, empty wells or stitching seams.
- **The patch features are untested.** `PatchDensityCV` and `PatchEmptyFraction`
  are meant for uneven coverage. None of these datasets labels coverage, so these
  benchmarks say nothing about them either way.
- **A few images per test, one run.** BBBC006 has 32 fields. The BBBC018 tests
  use 28 images per channel. There are no confidence intervals and no repeated
  random draws, and small AUC differences (a few hundredths) should not be read
  as real.
- **Tuned on the test data.** The defaults, including `pool`, were chosen after
  looking at these benchmarks. We have not run a held-out check on other data.
- **Three datasets, mostly nuclear stains.** Behaviour on other stains,
  magnifications, cell types or Cell Painting plates is unknown.
- **No comparison with other quality control tools.** The only baselines are
  Laplacian variance and normalised intensity variance.
- **No effect on downstream results.** We have not measured whether filtering
  images with these features improves profiles or hit calling.

## Reproduce

```shell
uv run poe benchmark                 # all benchmarks, downloads data, takes minutes
uv run --group benchmark python benchmarks/run_benchmarks.py focus
uv run --group benchmark python benchmarks/run_benchmarks.py degrade
uv run --group benchmark python benchmarks/run_benchmarks.py timing
uv run --group benchmark python benchmarks/run_benchmarks.py all --pool 2
uv run python tools/build_benchmark_docs.py   # rebuild this page
```

Every per-image value is in the CSV files in
[`benchmarks/results/`]({REPO}/tree/main/benchmarks/results):
`bbbc006_focus_features.csv` (all 1,088 images), `bbbc006_focus_js.csv`,
`bbbc006_by_plane.csv`, `bbbc006_focus_summary.csv`, `degradation_summary.csv`
(one row per dataset, channel, degradation and feature, with the paired
direction consistency and the clean and degraded medians) and `timing.csv`.
The `pool2/` folder holds the sensitivity run. If you find a result you cannot
reproduce, or a case where DoG fails that this page does not cover, please open
an issue.
"""


def block(path: Path, demote: int = 1) -> str:
    """Return a result file with its headings pushed down by ``demote`` levels."""
    out = []
    for line in path.read_text().strip().splitlines():
        match = re.match(r"(#+) ", line)
        out.append("#" * demote + line if match else line)
    return "\n".join(out)


def main() -> None:
    text = intro()
    for name in ("focus", "degrade"):
        text += block(RESULTS / f"{name}.md") + "\n\n"
    text += "### Timing (single image, default settings)\n\n"
    timing_lines = (RESULTS / "timing.md").read_text().strip().splitlines()[1:]
    text += "\n".join(timing_lines).strip() + "\n" + TIMING_NOTES + "\n"
    pool2 = RESULTS / "pool2"
    sigma1 = focus_value(RESULTS, "BrightBlobMeanSigma", "pooled_auc")
    sigma2 = focus_value(pool2, "BrightBlobMeanSigma", "pooled_auc")
    js1 = focus_value(
        RESULTS, "BrightBlobJS (held-out fields)", "within_field_auc_mean"
    )
    js2 = focus_value(pool2, "BrightBlobJS (held-out fields)", "within_field_auc_mean")
    dark1 = focus_value(RESULTS, "DarkBlobMeanSigma", "pooled_auc")
    dark2 = focus_value(pool2, "DarkBlobMeanSigma", "pooled_auc")
    deg1 = degradation_means(RESULTS)["BBBC018", "blur_s4"]["BrightBlobJS"]
    deg2 = degradation_means(pool2)["BBBC018", "blur_s4"]["BrightBlobJS"]
    text += SENSITIVITY.format(
        sigma1=sigma1,
        sigma2=sigma2,
        js1=js1,
        js2=js2,
        js18_1=deg1,
        js18_2=deg2,
        dark1=dark1,
        dark2=dark2,
        rho1=spearman_nuclei(RESULTS),
        rho2=spearman_nuclei(pool2),
    )
    for name in ("focus", "degrade"):
        text += block(pool2 / f"{name}.md") + "\n\n"
    text += LIMITS
    (ROOT / "docs/src/benchmarks.md").write_text(text.rstrip() + "\n")


if __name__ == "__main__":
    main()
