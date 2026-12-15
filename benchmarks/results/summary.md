## BBBC006 focus (32 fields x 34 planes, 1088 images)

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

## Degradation of in-focus images (BBBC018, RODARE 3001)

Direction-free AUC of clean vs degraded copies of the same held-out images (mean over channels). JS columns use a reference fitted on disjoint images of the same channel.

### BBBC018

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

### RODARE3001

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

## Timing (single image, default settings)

| image                  | rust_ms_median | scipy_reference_ms_median | speedup |
| :--------------------- | -------------: | ------------------------: | ------: |
| BBBC018 512x512        |          17.59 |                    123.85 |    7.04 |
| RODARE 520x696         |          23.15 |                    143.68 |    6.21 |
| BBBC006 520x696 16-bit |          23.73 |                    158.03 |    6.66 |

64 images with 1 thread: 1.62 s; default thread pool: 0.22 s (7.3x).
