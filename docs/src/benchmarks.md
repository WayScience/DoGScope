# Benchmarks

This page reports everything we have measured so far, including where DoG
features do worse than a simple baseline. The tables are generated from the
parquet files in [`benchmarks/results/`](https://github.com/WayScience/DoGScope/tree/main/benchmarks/results) by
`tools/build_benchmark_docs.py`, and every number quoted in the text below is
read from those files. No private data is used.

## Short version

- **Real defocus (BBBC006).** The blob size feature `BrightBlobMeanSigma`
  separated in-focus from out-of-focus planes better than the Laplacian
  variance baseline when fields are pooled (AUC 0.94 against
  0.86) and about as well within a field. The JS distance needs a
  reference fitted on other fields, so it is scored on 16
  fields. On those same fields `BrightBlobJS` is no better than Laplacian
  variance when fields are pooled (0.87 against
  0.90) and about equal within a
  field (0.97 against
  0.96).
- **Synthetic degradation (BBBC018, RODARE 3001).** Laplacian variance is the
  stronger single detector of mild blur, noise and clipping. DoG features
  catch strong blur and are competitive on half-field blur. See the
  head-to-head table below.
- **Blob counts mostly measure cell density.** `BrightBlobCount` correlates
  with the dataset's own nucleus counts (Spearman 0.88).
  Do not read a low count as a focus problem without checking density.
- **Dark-blob features are unreliable on this evidence.** `DarkBlobJS` has a
  pooled AUC of 0.85 on the held-out fields, below
  the Laplacian baseline (0.90), and
  its worst field scores 0.12 (below 0.5 means
  it moved the wrong way in that field). Its ranking also changes between
  `pool=1` and `pool=2`.
- **DoG is meant to add to existing measures, not replace them.** Nothing here
  shows it beats Laplacian variance overall, and the settings were chosen
  after looking at these same data, so expect results on new data to be
  somewhat worse.

## Figures

The montage shows the detector's behavior on four cases: one BBBC006 field far
out of focus (z = 0) and in focus (z = 17), and one BBBC018 image before and
after half-field blur. DoG detections of the default settings are drawn on top
(blue = bright center, red = dark center):

```{image} _static/figures/dogscope_montage.png
:alt: Four microscopy panels with detected DoG blobs marked: a BBBC006 field far out of focus, the same field in focus, a BBBC018 image, and the same BBBC018 image with its left half blurred
:width: 96%
```

The focus signal across the z-stack (mean over the 32 fields; the shaded band
is the in-focus range):

```{image} _static/figures/focus_curve.png
:alt: Line chart of two focus features across the 34 focal planes of BBBC006, peaking inside the shaded in-focus band
:width: 96%
```

Head-to-head separation AUC on the synthetic degradations:

```{image} _static/figures/degradation_bars.png
:alt: Bar chart comparing Laplacian variance against the best DoG feature on each synthetic degradation
:width: 96%
```

These figures are rendered by `tools/make_figures.py` from the same parquet
results and the cached public images. Regenerate them with
`uv run --group benchmark python tools/make_figures.py`.

## What was run

| Dataset                                            | Used for                                                                                    | Terms            |
| -------------------------------------------------- | ------------------------------------------------------------------------------------------- | ---------------- |
| [BBBC006](https://bbbc.broadinstitute.org/BBBC006) | Real defocus: U2OS z-stacks, 16-bit, 696 x 520, planes 11-23 labelled in focus by an expert | Copyright waived |
| [BBBC018](https://bbbc.broadinstitute.org/BBBC018) | Clean HT29 fields (DNA, actin, pH3), 512 x 512, for controlled degradation                  | CC BY-NC-SA 3.0  |
| [RODARE 3001](https://rodare.hzdr.de/record/3001)  | Clean HeLa fields (nuclei, cytoplasm), 520 x 696, test split, for controlled degradation    | CC-BY-4.0        |

Images are downloaded on demand and cached locally. They are never
redistributed with this package.

- **Focus test.** 32 BBBC006 fields (every 24th of 768) at all 34 z planes,
  1,088 images. Planes 11 to 23 are the in-focus class, the other 21 planes are
  out of focus. *Pooled* AUC mixes all fields, so differences in cell density
  and staining count against a feature. *Within-field* AUC compares planes of
  the same field, which is the fair test of a focus signal; the table gives the
  mean and the worst of the 32 fields.
- **Degradation test.** Every second image of each channel, so
  28 images per BBBC018 channel and 80 per RODARE channel
  (the first 320 RODARE test images, nuclei and cytoplasm). Each image is
  compared with degraded copies of itself, and the AUC is *unpaired*: clean
  images against degraded images, as a screen would see them. Degradations:
  Gaussian blur with sigma 1, 2 and 4 pixels; Gaussian noise with standard
  deviation 0.5 or 1.0 times the image's own; blur of sigma 4 on the left half
  of the field only (the strongest blur level, fixed so that every dataset gets
  the same partial-focus case); clipping every pixel above the 99th percentile.
- **AUC.** 0.5 means a feature does not separate the two groups and 1.0 means
  it separates them perfectly. The degradation tables use a *direction-free*
  AUC (the larger of AUC and 1 minus AUC), because the tables compare many
  features. That makes chance level greater than 0.5: about
  0.56 for 28 against 28 images and
  0.54 for 80 against 80. **Treat BBBC018
  values below about 0.65 as indistinguishable from chance.** The focus table
  states the direction separately.
- **Baselines.** The variance of the Laplacian and the intensity variance,
  both divided by the squared mean so they do not depend on brightness.
- **JS features.** These use a reference fitted on different images from the
  ones scored, so the two sets never overlap. For BBBC006 the reference is
  fitted on planes 14 to 18 (the middle of the in-focus range, so it uses the
  focus labels) of every other field, and the JS rows are scored on the other
  16 fields only. For BBBC018 and RODARE the reference is fitted on
  every other clean image of the channel and scored on the rest.
- **Random numbers.** The noise uses a fixed seed (7). There is a single run, so
  there are no confidence intervals.

## Head-to-head on synthetic degradation

Mean over channels of the direction-free AUC, default settings (`pool=1`). The
DoG column shows the highest of the 13 DoG features in each row, picked
*after* seeing the results. It is the best case for DoG, and a user could not
have known in advance which feature to use. The result column calls it a tie
when the two are within 0.03 AUC.

| Dataset    | Degradation        | Laplacian variance | Best of the 13 DoG features | Result             |
| ---------- | ------------------ | -----------------: | --------------------------- | ------------------ |
| BBBC018    | blur_s1            |               1.00 | DarkBrightRatio 0.69        | Laplacian variance |
| BBBC018    | blur_s2            |               1.00 | DarkBlobJS 0.81             | Laplacian variance |
| BBBC018    | blur_s4            |               1.00 | DarkBlobJS 1.00             | tie                |
| BBBC018    | clipped_p99        |               0.72 | BrightBlobMeanSigma 0.56    | Laplacian variance |
| BBBC018    | half_field_blur_s4 |               0.89 | BrightBlobMeanSigma 0.88    | tie                |
| BBBC018    | noise_x0.5         |               0.95 | DarkBrightRatio 0.74        | Laplacian variance |
| BBBC018    | noise_x1           |               0.98 | BrightBlobMeanResponse 0.78 | Laplacian variance |
| RODARE3001 | blur_s1            |               0.99 | DarkBrightRatio 0.82        | Laplacian variance |
| RODARE3001 | blur_s2            |               1.00 | DarkBlobJS 0.98             | tie                |
| RODARE3001 | blur_s4            |               1.00 | DarkBlobJS 1.00             | tie                |
| RODARE3001 | clipped_p99        |               0.70 | DarkBrightRatio 0.58        | Laplacian variance |
| RODARE3001 | half_field_blur_s4 |               0.84 | DarkBlobMeanSigma 0.93      | DoG                |
| RODARE3001 | noise_x0.5         |               1.00 | PatchEmptyFraction 0.79     | Laplacian variance |
| RODARE3001 | noise_x1           |               1.00 | BrightBlobMeanResponse 0.94 | Laplacian variance |

Of 14 dataset and degradation pairs, Laplacian variance wins 9, DoG wins 1 and 4 are tied (within 0.03 AUC).

## Focus on matched fields

The focus tables further down mix two field sets: the baseline and count rows
use all 32 fields, while the JS rows can only be scored on the 16
fields that did not fit the reference. This table scores every feature on those
same 16 fields, so the numbers can be compared directly.

| Feature                     | Pooled AUC | Within-field AUC, mean | Within-field AUC, worst field |
| --------------------------- | ---------: | ---------------------: | ----------------------------: |
| Baseline_LaplacianVariance  |      0.897 |                  0.961 |                         0.927 |
| Baseline_NormalizedVariance |      0.860 |                  0.951 |                         0.923 |
| BrightBlobMeanSigma         |      0.955 |                  0.965 |                         0.938 |
| BrightBlobJS                |      0.873 |                  0.975 |                         0.949 |
| DarkBlobJS                  |      0.848 |                  0.899 |                         0.122 |

## Results at default settings (`pool=1`)

### BBBC006 focus (32 fields x 34 planes, 1088 images)

AUC is direction-free (0.5 = no separation, 1 = perfect) for in-focus (z 11-23) vs out-of-focus. *Within-field* compares planes of the same field; the JS rows use a reference fitted on other fields and are oriented so that a larger distance means out of focus.

| feature                        | higher_when_in_focus | pooled_auc | within_field_auc_mean | within_field_auc_min | spearman_vs_abs_z_offset |
| :----------------------------- | :------------------- | ---------: | --------------------: | -------------------: | -----------------------: |
| BrightBlobCount                | True                 |      0.758 |                 0.962 |                 0.74 |                   -0.481 |
| DarkBlobCount                  | True                 |      0.834 |                 0.946 |                0.672 |                   -0.589 |
| BrightBlobDensity              | True                 |      0.758 |                 0.962 |                 0.74 |                   -0.481 |
| DarkBlobDensity                | True                 |      0.834 |                 0.946 |                0.672 |                   -0.589 |
| DarkBrightRatio                | True                 |      0.843 |                  0.87 |                0.515 |                    -0.57 |
| BrightBlobMeanResponse         | True                 |      0.682 |                 0.773 |                0.502 |                   -0.406 |
| DarkBlobMeanResponse           | False                |      0.712 |                 0.858 |                0.542 |                    0.408 |
| BrightBlobMeanSigma            | False                |      0.943 |                 0.958 |                0.734 |                     0.79 |
| DarkBlobMeanSigma              | False                |       0.92 |                 0.951 |                0.711 |                    0.687 |
| PatchDensityCV                 | True                 |      0.588 |                 0.826 |                0.564 |                   -0.131 |
| PatchEmptyFraction             | True                 |      0.503 |                 0.558 |                  0.5 |                    0.001 |
| Baseline_LaplacianVariance     | True                 |      0.859 |                 0.951 |                0.718 |                   -0.584 |
| Baseline_NormalizedVariance    | True                 |      0.857 |                 0.944 |                0.692 |                   -0.641 |
| BrightBlobJS (held-out fields) | False                |      0.873 |                 0.975 |                0.949 |                    0.685 |
| DarkBlobJS (held-out fields)   | False                |      0.848 |                 0.899 |                0.122 |                    0.554 |

Spearman(BrightBlobCount, dataset nucleus count) at z=16: 0.878 over 32 fields.

### Degradation of in-focus images (BBBC018, RODARE 3001)

Direction-free AUC of clean vs degraded copies of the same held-out images (mean over channels). JS columns use a reference fitted on disjoint images of the same channel.

#### BBBC018

| feature                     | blur_s1 | blur_s2 | blur_s4 | clipped_p99 | half_field_blur_s4 | noise_x0.5 | noise_x1 |
| :-------------------------- | ------: | ------: | ------: | ----------: | -----------------: | ---------: | -------: |
| Baseline_LaplacianVariance  |       1 |       1 |       1 |        0.72 |               0.89 |       0.95 |     0.98 |
| Baseline_NormalizedVariance |    0.58 |    0.65 |    0.78 |         0.7 |               0.67 |       0.62 |     0.77 |
| BrightBlobCount             |    0.63 |    0.55 |    0.67 |        0.56 |               0.66 |       0.55 |     0.61 |
| BrightBlobDensity           |    0.63 |    0.55 |    0.67 |        0.56 |               0.66 |       0.55 |     0.61 |
| BrightBlobJS                |    0.56 |    0.77 |    0.99 |        0.54 |               0.66 |       0.52 |     0.53 |
| BrightBlobMeanResponse      |    0.58 |    0.57 |    0.61 |        0.55 |               0.59 |       0.61 |     0.78 |
| BrightBlobMeanSigma         |    0.58 |    0.69 |    0.97 |        0.56 |               0.88 |       0.62 |     0.71 |
| DarkBlobCount               |    0.63 |    0.61 |    0.65 |        0.56 |               0.65 |       0.59 |     0.64 |
| DarkBlobDensity             |    0.63 |    0.61 |    0.65 |        0.56 |               0.65 |       0.59 |     0.64 |
| DarkBlobJS                  |    0.63 |    0.81 |       1 |        0.56 |               0.74 |       0.57 |     0.53 |
| DarkBlobMeanResponse        |    0.57 |    0.61 |    0.63 |        0.53 |               0.59 |       0.62 |     0.76 |
| DarkBlobMeanSigma           |    0.55 |    0.73 |    0.97 |        0.52 |                0.8 |       0.66 |     0.69 |
| DarkBrightRatio             |    0.69 |    0.68 |    0.56 |        0.55 |               0.54 |       0.74 |     0.73 |
| PatchDensityCV              |    0.57 |    0.53 |    0.57 |        0.53 |               0.69 |       0.62 |     0.75 |
| PatchEmptyFraction          |    0.52 |    0.53 |    0.59 |        0.52 |               0.61 |       0.67 |     0.73 |

#### RODARE3001

| feature                     | blur_s1 | blur_s2 | blur_s4 | clipped_p99 | half_field_blur_s4 | noise_x0.5 | noise_x1 |
| :-------------------------- | ------: | ------: | ------: | ----------: | -----------------: | ---------: | -------: |
| Baseline_LaplacianVariance  |    0.99 |       1 |       1 |         0.7 |               0.84 |          1 |        1 |
| Baseline_NormalizedVariance |    0.65 |     0.8 |     0.9 |        0.79 |               0.76 |       0.79 |     0.93 |
| BrightBlobCount             |    0.64 |    0.68 |    0.77 |        0.53 |               0.63 |        0.6 |     0.72 |
| BrightBlobDensity           |    0.64 |    0.68 |    0.77 |        0.53 |               0.63 |        0.6 |     0.72 |
| BrightBlobJS                |    0.61 |     0.9 |    0.98 |        0.51 |               0.82 |       0.63 |     0.73 |
| BrightBlobMeanResponse      |    0.58 |    0.71 |    0.77 |        0.55 |               0.59 |       0.72 |     0.94 |
| BrightBlobMeanSigma         |     0.8 |    0.73 |       1 |        0.55 |               0.91 |       0.71 |     0.81 |
| DarkBlobCount               |    0.61 |     0.6 |    0.82 |        0.51 |               0.68 |        0.7 |     0.73 |
| DarkBlobDensity             |    0.61 |     0.6 |    0.82 |        0.51 |               0.68 |        0.7 |     0.73 |
| DarkBlobJS                  |    0.63 |    0.98 |       1 |        0.52 |               0.88 |       0.64 |     0.74 |
| DarkBlobMeanResponse        |     0.6 |    0.76 |     0.8 |        0.51 |               0.56 |       0.71 |     0.92 |
| DarkBlobMeanSigma           |    0.54 |    0.94 |       1 |        0.55 |               0.93 |       0.77 |      0.8 |
| DarkBrightRatio             |    0.82 |    0.85 |    0.83 |        0.58 |               0.67 |       0.78 |     0.72 |
| PatchDensityCV              |    0.53 |    0.53 |    0.53 |         0.5 |               0.61 |       0.64 |     0.82 |
| PatchEmptyFraction          |    0.52 |    0.54 |    0.52 |        0.51 |               0.52 |       0.79 |     0.86 |

### Timing (single image, default settings)

| image                  | rust_ms_median | scipy_reference_ms_median | speedup |
| :--------------------- | -------------: | ------------------------: | ------: |
| BBBC018 512x512        |          17.59 |                    123.85 |    7.04 |
| RODARE 520x696         |          23.15 |                    143.68 |    6.21 |
| BBBC006 520x696 16-bit |          23.73 |                    158.03 |    6.66 |

64 images with 1 thread: 1.62 s; default thread pool: 0.22 s (7.3x).

How to read the timing:

- Measured on an Apple M4 Pro (12 cores) on one machine, 20 runs per image
  for the Rust code and 3 for the reference. The values are medians.
- The comparison is against this repository's own NumPy and SciPy version of the
  same algorithm (`tests/reference_impl.py`), which also serves as the parity
  oracle. It is not an optimised third-party library, and other
  implementations may be faster.
- We did not time Laplacian variance or the other baselines. Laplacian variance
  is a single small filter, so it is expected to be cheaper than the DoG
  pyramid, but that is not measured here.
- The thread pool speedup is from one batch of 64 copies of the same image.

## Sensitivity to `pool`

`pool` is the factor by which the image is area-averaged before detection. The
project started with `pool=2`, which is faster. Both settings were run on the
same data, and neither wins everywhere.

- At `pool=1` against `pool=2`: `BrightBlobMeanSigma` pooled AUC 0.94
  against 0.90; within-field `BrightBlobJS` 0.97 against 0.90.
  `pool=1` is better on both. The BBBC018 blur results for `BrightBlobJS` also
  collapse at `pool=2` (blur sigma 4: 0.99 at `pool=1`, 0.54 at
  `pool=2`).
- `pool=2` is better for the dark-blob features on BBBC006
  (`DarkBlobMeanSigma` pooled AUC 0.93 at `pool=2`, 0.92 at
  `pool=1`) and for the correlation of `BrightBlobCount` with nucleus counts
  (Spearman 0.96 at `pool=2`, 0.88 at `pool=1`).

`pool=1` is the default because it keeps native resolution and wins on the
bright-blob features that matter most for nuclear stains. We chose it by looking
at these results, so the comparison favours it. Revisit the choice for other
stains.

### BBBC006 focus (32 fields x 34 planes, 1088 images)

AUC is direction-free (0.5 = no separation, 1 = perfect) for in-focus (z 11-23) vs out-of-focus. *Within-field* compares planes of the same field; the JS rows use a reference fitted on other fields and are oriented so that a larger distance means out of focus.

| feature                        | higher_when_in_focus | pooled_auc | within_field_auc_mean | within_field_auc_min | spearman_vs_abs_z_offset |
| :----------------------------- | :------------------- | ---------: | --------------------: | -------------------: | -----------------------: |
| BrightBlobCount                | True                 |        0.7 |                 0.925 |                0.546 |                   -0.394 |
| DarkBlobCount                  | True                 |      0.815 |                 0.925 |                0.571 |                   -0.574 |
| BrightBlobDensity              | True                 |        0.7 |                 0.925 |                0.546 |                   -0.394 |
| DarkBlobDensity                | True                 |      0.815 |                 0.925 |                0.571 |                   -0.574 |
| DarkBrightRatio                | True                 |      0.856 |                 0.896 |                0.509 |                   -0.607 |
| BrightBlobMeanResponse         | True                 |      0.781 |                 0.907 |                0.652 |                   -0.551 |
| DarkBlobMeanResponse           | False                |      0.699 |                 0.837 |                0.505 |                    0.402 |
| BrightBlobMeanSigma            | False                |      0.899 |                 0.938 |                 0.69 |                    0.721 |
| DarkBlobMeanSigma              | False                |      0.925 |                 0.949 |                0.634 |                    0.711 |
| PatchDensityCV                 | True                 |       0.59 |                 0.819 |                0.522 |                   -0.144 |
| PatchEmptyFraction             | True                 |      0.507 |                 0.555 |                  0.5 |                   -0.008 |
| Baseline_LaplacianVariance     | True                 |      0.859 |                 0.951 |                0.718 |                   -0.584 |
| Baseline_NormalizedVariance    | True                 |      0.857 |                 0.944 |                0.692 |                   -0.641 |
| BrightBlobJS (held-out fields) | False                |      0.817 |                 0.903 |                0.769 |                    0.607 |
| DarkBlobJS (held-out fields)   | False                |      0.904 |                 0.954 |                0.799 |                    0.662 |

Spearman(BrightBlobCount, dataset nucleus count) at z=16: 0.962 over 32 fields.

### Degradation of in-focus images (BBBC018, RODARE 3001)

Direction-free AUC of clean vs degraded copies of the same held-out images (mean over channels). JS columns use a reference fitted on disjoint images of the same channel.

#### BBBC018

| feature                     | blur_s1 | blur_s2 | blur_s4 | clipped_p99 | half_field_blur_s4 | noise_x0.5 | noise_x1 |
| :-------------------------- | ------: | ------: | ------: | ----------: | -----------------: | ---------: | -------: |
| Baseline_LaplacianVariance  |       1 |       1 |       1 |        0.72 |               0.89 |       0.95 |     0.98 |
| Baseline_NormalizedVariance |    0.58 |    0.65 |    0.78 |         0.7 |               0.67 |       0.62 |     0.77 |
| BrightBlobCount             |    0.63 |    0.71 |    0.74 |        0.58 |               0.67 |       0.56 |      0.6 |
| BrightBlobDensity           |    0.63 |    0.71 |    0.74 |        0.58 |               0.67 |       0.56 |      0.6 |
| BrightBlobJS                |    0.58 |    0.62 |    0.54 |        0.54 |               0.56 |       0.51 |      0.6 |
| BrightBlobMeanResponse      |    0.53 |    0.53 |    0.62 |        0.54 |               0.58 |       0.56 |     0.67 |
| BrightBlobMeanSigma         |    0.52 |    0.59 |    0.67 |        0.53 |               0.59 |       0.55 |     0.57 |
| DarkBlobCount               |    0.62 |    0.67 |    0.65 |        0.56 |               0.56 |       0.53 |     0.53 |
| DarkBlobDensity             |    0.62 |    0.67 |    0.65 |        0.56 |               0.56 |       0.53 |     0.53 |
| DarkBlobJS                  |    0.59 |     0.6 |    0.68 |        0.54 |               0.53 |       0.52 |     0.56 |
| DarkBlobMeanResponse        |    0.57 |    0.59 |    0.59 |        0.53 |               0.57 |       0.63 |     0.78 |
| DarkBlobMeanSigma           |    0.58 |    0.63 |    0.64 |        0.53 |               0.58 |       0.59 |     0.68 |
| DarkBrightRatio             |    0.56 |    0.55 |    0.65 |        0.56 |               0.55 |       0.58 |     0.62 |
| PatchDensityCV              |    0.61 |    0.64 |    0.65 |        0.54 |               0.56 |       0.52 |     0.54 |
| PatchEmptyFraction          |    0.59 |     0.6 |    0.61 |        0.54 |               0.55 |       0.52 |     0.54 |

#### RODARE3001

| feature                     | blur_s1 | blur_s2 | blur_s4 | clipped_p99 | half_field_blur_s4 | noise_x0.5 | noise_x1 |
| :-------------------------- | ------: | ------: | ------: | ----------: | -----------------: | ---------: | -------: |
| Baseline_LaplacianVariance  |    0.99 |       1 |       1 |         0.7 |               0.84 |          1 |        1 |
| Baseline_NormalizedVariance |    0.65 |     0.8 |     0.9 |        0.79 |               0.76 |       0.79 |     0.93 |
| BrightBlobCount             |    0.56 |    0.66 |    0.67 |        0.55 |               0.59 |       0.51 |     0.53 |
| BrightBlobDensity           |    0.56 |    0.66 |    0.67 |        0.55 |               0.59 |       0.51 |     0.53 |
| BrightBlobJS                |    0.51 |    0.52 |    0.75 |        0.52 |               0.64 |       0.52 |     0.53 |
| BrightBlobMeanResponse      |    0.51 |     0.6 |    0.81 |        0.53 |               0.66 |       0.63 |     0.87 |
| BrightBlobMeanSigma         |    0.57 |    0.72 |    0.76 |        0.55 |                0.7 |       0.51 |     0.55 |
| DarkBlobCount               |    0.55 |    0.65 |    0.65 |        0.51 |               0.58 |       0.54 |     0.59 |
| DarkBlobDensity             |    0.55 |    0.65 |    0.65 |        0.51 |               0.58 |       0.54 |     0.59 |
| DarkBlobJS                  |    0.53 |    0.53 |    0.74 |         0.5 |               0.59 |       0.52 |     0.61 |
| DarkBlobMeanResponse        |    0.51 |    0.61 |    0.69 |        0.51 |               0.61 |       0.64 |     0.91 |
| DarkBlobMeanSigma           |    0.56 |     0.7 |    0.84 |         0.5 |               0.71 |        0.6 |      0.7 |
| DarkBrightRatio             |    0.51 |    0.57 |    0.89 |        0.54 |               0.74 |       0.59 |     0.74 |
| PatchDensityCV              |    0.52 |    0.55 |    0.57 |         0.5 |               0.54 |       0.51 |     0.54 |
| PatchEmptyFraction          |    0.51 |    0.53 |    0.56 |         0.5 |               0.54 |       0.51 |     0.53 |

## What this does not show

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
- **Tuned on the test data.** The defaults, including `pool` and the response
  threshold, were chosen after looking at these benchmarks. We have not run a
  held-out check on other data.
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
uv run --group benchmark python tools/make_figures.py           # figures for this page
uv run --group benchmark python tools/build_benchmark_docs.py   # rebuild this page
```

Every per-image value is in the parquet files in
[`benchmarks/results/`](https://github.com/WayScience/DoGScope/tree/main/benchmarks/results):
`bbbc006_focus_features.parquet` (all 1,088 images), `bbbc006_focus_js.parquet`,
`bbbc006_by_plane.parquet`, `bbbc006_focus_summary.parquet`,
`degradation_summary.parquet` (one row per dataset, channel, degradation and
feature, with the paired direction consistency and the clean and degraded
medians) and `timing.parquet`; read them with
`pandas.read_parquet("benchmarks/results/<name>.parquet")`. The `pool2/` folder
holds the sensitivity run. If you find a result you cannot reproduce, or a case
where DoG fails that this page does not cover, please open an issue.
