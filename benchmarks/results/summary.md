## BBBC006 focus (32 fields x 34 planes, 1088 images)

AUC is direction-free (0.5 = no separation, 1 = perfect) for in-focus (z 11-23) vs out-of-focus. *Within-field* compares planes of the same field; the JS rows use a reference fitted on other fields and are oriented so that a larger distance means out of focus.

| feature                        | higher_when_in_focus | pooled_auc | within_field_auc_mean | within_field_auc_min | spearman_vs_abs_z_offset |
| :----------------------------- | :------------------- | ---------: | --------------------: | -------------------: | -----------------------: |
| BrightBlobCount                | True                 |       0.76 |                 0.961 |                0.745 |                   -0.466 |
| DarkBlobCount                  | True                 |      0.818 |                  0.94 |                0.679 |                   -0.521 |
| BrightBlobDensity              | True                 |       0.76 |                 0.961 |                0.745 |                   -0.466 |
| DarkBlobDensity                | True                 |      0.818 |                  0.94 |                0.679 |                   -0.521 |
| DarkBrightRatio                | True                 |      0.805 |                 0.828 |                0.502 |                   -0.452 |
| BrightBlobMeanResponse         | True                 |      0.688 |                  0.82 |                0.564 |                   -0.436 |
| DarkBlobMeanResponse           | True                 |      0.585 |                 0.693 |                 0.52 |                   -0.255 |
| BrightBlobMeanSigma            | False                |      0.943 |                 0.961 |                0.731 |                    0.759 |
| DarkBlobMeanSigma              | False                |      0.855 |                 0.881 |                0.718 |                    0.497 |
| PatchDensityCV                 | True                 |      0.559 |                 0.795 |                0.524 |                   -0.067 |
| PatchEmptyFraction             | True                 |      0.503 |                 0.568 |                  0.5 |                    0.007 |
| Baseline_LaplacianVariance     | True                 |      0.859 |                 0.951 |                0.718 |                   -0.584 |
| Baseline_NormalizedVariance    | True                 |      0.857 |                 0.944 |                0.692 |                   -0.641 |
| BrightBlobJS (held-out fields) | False                |      0.873 |                 0.974 |                0.934 |                    0.673 |
| DarkBlobJS (held-out fields)   | False                |      0.827 |                 0.888 |                0.297 |                    0.492 |

Spearman(BrightBlobCount, dataset nucleus count) at z=16: 0.891 over 32 fields.

## Degradation of in-focus images (BBBC018, RODARE 3001)

Direction-free AUC of clean vs degraded copies of the same held-out images (mean over channels). JS columns use a reference fitted on disjoint images of the same channel.

### BBBC018

| feature                     | blur_s1 | blur_s2 | blur_s4 | clipped_p90 | half_field_blur_s4 | noise_x0.5 | noise_x1 |
| :-------------------------- | ------: | ------: | ------: | ----------: | -----------------: | ---------: | -------: |
| Baseline_LaplacianVariance  |       1 |       1 |       1 |        0.97 |               0.89 |       0.95 |     0.98 |
| Baseline_NormalizedVariance |    0.58 |    0.65 |    0.78 |        0.96 |               0.67 |       0.62 |     0.77 |
| BrightBlobCount             |    0.61 |    0.55 |    0.64 |        0.77 |               0.64 |       0.53 |     0.61 |
| BrightBlobDensity           |    0.61 |    0.55 |    0.64 |        0.77 |               0.64 |       0.53 |     0.61 |
| BrightBlobJS                |    0.61 |    0.79 |    0.99 |        0.64 |               0.68 |       0.53 |     0.53 |
| BrightBlobMeanResponse      |    0.57 |    0.59 |    0.58 |        0.68 |               0.54 |       0.73 |     0.82 |
| BrightBlobMeanSigma         |    0.61 |    0.68 |    0.98 |        0.71 |               0.87 |       0.64 |      0.7 |
| DarkBlobCount               |    0.61 |    0.58 |    0.64 |        0.71 |               0.64 |       0.57 |     0.62 |
| DarkBlobDensity             |    0.61 |    0.58 |    0.64 |        0.71 |               0.64 |       0.57 |     0.62 |
| DarkBlobJS                  |    0.55 |    0.89 |       1 |        0.66 |               0.77 |       0.55 |     0.57 |
| DarkBlobMeanResponse        |    0.59 |     0.6 |    0.54 |        0.64 |               0.54 |       0.73 |     0.83 |
| DarkBlobMeanSigma           |    0.63 |    0.77 |    0.96 |        0.71 |               0.81 |       0.64 |     0.73 |
| DarkBrightRatio             |    0.65 |    0.67 |    0.57 |        0.64 |               0.54 |       0.73 |     0.71 |
| PatchDensityCV              |    0.55 |    0.53 |    0.53 |        0.78 |               0.65 |       0.65 |     0.78 |
| PatchEmptyFraction          |    0.51 |    0.53 |    0.57 |        0.71 |               0.57 |        0.7 |     0.73 |

### RODARE3001

| feature                     | blur_s1 | blur_s2 | blur_s4 | clipped_p90 | half_field_blur_s4 | noise_x0.5 | noise_x1 |
| :-------------------------- | ------: | ------: | ------: | ----------: | -----------------: | ---------: | -------: |
| Baseline_LaplacianVariance  |    0.99 |       1 |       1 |        0.95 |               0.84 |          1 |        1 |
| Baseline_NormalizedVariance |    0.65 |     0.8 |     0.9 |        0.96 |               0.76 |       0.79 |     0.93 |
| BrightBlobCount             |    0.65 |    0.71 |    0.75 |        0.86 |               0.61 |       0.69 |     0.76 |
| BrightBlobDensity           |    0.65 |    0.71 |    0.75 |        0.86 |               0.61 |       0.69 |     0.76 |
| BrightBlobJS                |    0.61 |    0.87 |    0.99 |         0.8 |               0.82 |       0.71 |     0.73 |
| BrightBlobMeanResponse      |    0.57 |    0.72 |    0.73 |        0.91 |                0.6 |       0.95 |     0.98 |
| BrightBlobMeanSigma         |     0.8 |    0.79 |       1 |        0.73 |               0.91 |       0.85 |     0.82 |
| DarkBlobCount               |    0.61 |    0.53 |    0.82 |        0.78 |               0.67 |       0.74 |     0.74 |
| DarkBlobDensity             |    0.61 |    0.53 |    0.82 |        0.78 |               0.67 |       0.74 |     0.74 |
| DarkBlobJS                  |    0.62 |    0.97 |       1 |        0.73 |               0.89 |       0.65 |     0.78 |
| DarkBlobMeanResponse        |    0.54 |    0.76 |    0.74 |        0.83 |               0.54 |       0.95 |     0.97 |
| DarkBlobMeanSigma           |    0.58 |    0.92 |       1 |        0.79 |               0.94 |       0.82 |     0.83 |
| DarkBrightRatio             |    0.82 |    0.85 |    0.84 |        0.75 |               0.69 |       0.71 |     0.74 |
| PatchDensityCV              |    0.54 |    0.54 |    0.54 |        0.78 |               0.58 |       0.76 |     0.88 |
| PatchEmptyFraction          |    0.52 |    0.55 |    0.54 |        0.74 |               0.53 |       0.85 |     0.85 |

## Timing (single image, default settings)

| image                  | rust_ms_median | scipy_reference_ms_median | speedup |
| :--------------------- | -------------: | ------------------------: | ------: |
| BBBC018 512x512        |          24.83 |                    181.77 |    7.32 |
| RODARE 520x696         |          33.02 |                    199.01 |    6.03 |
| BBBC006 520x696 16-bit |          31.21 |                    207.27 |    6.64 |

64 images with 1 thread: 2.11 s; default thread pool: 0.24 s (8.9x).
