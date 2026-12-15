## BBBC006 focus (32 fields x 34 planes, 1088 images)

AUC is direction-free (0.5 = no separation, 1 = perfect) for in-focus (z 11-23) vs out-of-focus. *Within-field* compares planes of the same field; the JS rows use a reference fitted on other fields and are oriented so that a larger distance means out of focus.

| feature                        | higher_when_in_focus   |   pooled_auc |   within_field_auc_mean |   within_field_auc_min |   spearman_vs_abs_z_offset |
|:-------------------------------|:-----------------------|-------------:|------------------------:|-----------------------:|---------------------------:|
| BrightBlobCount                | True                   |        0.7   |                   0.925 |                  0.546 |                     -0.394 |
| DarkBlobCount                  | True                   |        0.815 |                   0.925 |                  0.571 |                     -0.574 |
| BrightBlobDensity              | True                   |        0.7   |                   0.925 |                  0.546 |                     -0.394 |
| DarkBlobDensity                | True                   |        0.815 |                   0.925 |                  0.571 |                     -0.574 |
| DarkBrightRatio                | True                   |        0.856 |                   0.896 |                  0.509 |                     -0.607 |
| BrightBlobMeanResponse         | True                   |        0.781 |                   0.907 |                  0.652 |                     -0.551 |
| DarkBlobMeanResponse           | False                  |        0.699 |                   0.837 |                  0.505 |                      0.402 |
| BrightBlobMeanSigma            | False                  |        0.899 |                   0.938 |                  0.69  |                      0.721 |
| DarkBlobMeanSigma              | False                  |        0.925 |                   0.949 |                  0.634 |                      0.711 |
| PatchDensityCV                 | True                   |        0.59  |                   0.819 |                  0.522 |                     -0.144 |
| PatchEmptyFraction             | True                   |        0.507 |                   0.555 |                  0.5   |                     -0.008 |
| Baseline_LaplacianVariance     | True                   |        0.859 |                   0.951 |                  0.718 |                     -0.584 |
| Baseline_NormalizedVariance    | True                   |        0.857 |                   0.944 |                  0.692 |                     -0.641 |
| BrightBlobJS (held-out fields) | False                  |        0.817 |                   0.903 |                  0.769 |                      0.607 |
| DarkBlobJS (held-out fields)   | False                  |        0.904 |                   0.954 |                  0.799 |                      0.662 |

Spearman(BrightBlobCount, dataset nucleus count) at z=16: 0.962 over 32 fields.

## Degradation of in-focus images (BBBC018, RODARE 3001)

Direction-free AUC of clean vs degraded copies of the same held-out images (mean over channels). JS columns use a reference fitted on disjoint images of the same channel.

### BBBC018

| feature                     |   blur_s1 |   blur_s2 |   blur_s4 |   clipped_p99 |   half_field_blur_s4 |   noise_x0.5 |   noise_x1 |
|:----------------------------|----------:|----------:|----------:|--------------:|---------------------:|-------------:|-----------:|
| Baseline_LaplacianVariance  |      1    |      1    |      1    |          0.72 |                 0.89 |         0.95 |       0.98 |
| Baseline_NormalizedVariance |      0.58 |      0.65 |      0.78 |          0.7  |                 0.67 |         0.62 |       0.77 |
| BrightBlobCount             |      0.63 |      0.71 |      0.74 |          0.58 |                 0.67 |         0.56 |       0.6  |
| BrightBlobDensity           |      0.63 |      0.71 |      0.74 |          0.58 |                 0.67 |         0.56 |       0.6  |
| BrightBlobJS                |      0.58 |      0.62 |      0.54 |          0.54 |                 0.56 |         0.51 |       0.6  |
| BrightBlobMeanResponse      |      0.53 |      0.53 |      0.62 |          0.54 |                 0.58 |         0.56 |       0.67 |
| BrightBlobMeanSigma         |      0.52 |      0.59 |      0.67 |          0.53 |                 0.59 |         0.55 |       0.57 |
| DarkBlobCount               |      0.62 |      0.67 |      0.65 |          0.56 |                 0.56 |         0.53 |       0.53 |
| DarkBlobDensity             |      0.62 |      0.67 |      0.65 |          0.56 |                 0.56 |         0.53 |       0.53 |
| DarkBlobJS                  |      0.59 |      0.6  |      0.68 |          0.54 |                 0.53 |         0.52 |       0.56 |
| DarkBlobMeanResponse        |      0.57 |      0.59 |      0.59 |          0.53 |                 0.57 |         0.63 |       0.78 |
| DarkBlobMeanSigma           |      0.58 |      0.63 |      0.64 |          0.53 |                 0.58 |         0.59 |       0.68 |
| DarkBrightRatio             |      0.56 |      0.55 |      0.65 |          0.56 |                 0.55 |         0.58 |       0.62 |
| PatchDensityCV              |      0.61 |      0.64 |      0.65 |          0.54 |                 0.56 |         0.52 |       0.54 |
| PatchEmptyFraction          |      0.59 |      0.6  |      0.61 |          0.54 |                 0.55 |         0.52 |       0.54 |

### RODARE3001

| feature                     |   blur_s1 |   blur_s2 |   blur_s4 |   clipped_p99 |   half_field_blur_s4 |   noise_x0.5 |   noise_x1 |
|:----------------------------|----------:|----------:|----------:|--------------:|---------------------:|-------------:|-----------:|
| Baseline_LaplacianVariance  |      0.99 |      1    |      1    |          0.7  |                 0.84 |         1    |       1    |
| Baseline_NormalizedVariance |      0.65 |      0.8  |      0.9  |          0.79 |                 0.76 |         0.79 |       0.93 |
| BrightBlobCount             |      0.56 |      0.66 |      0.67 |          0.55 |                 0.59 |         0.51 |       0.53 |
| BrightBlobDensity           |      0.56 |      0.66 |      0.67 |          0.55 |                 0.59 |         0.51 |       0.53 |
| BrightBlobJS                |      0.51 |      0.52 |      0.75 |          0.52 |                 0.64 |         0.52 |       0.53 |
| BrightBlobMeanResponse      |      0.51 |      0.6  |      0.81 |          0.53 |                 0.66 |         0.63 |       0.87 |
| BrightBlobMeanSigma         |      0.57 |      0.72 |      0.76 |          0.55 |                 0.7  |         0.51 |       0.55 |
| DarkBlobCount               |      0.55 |      0.65 |      0.65 |          0.51 |                 0.58 |         0.54 |       0.59 |
| DarkBlobDensity             |      0.55 |      0.65 |      0.65 |          0.51 |                 0.58 |         0.54 |       0.59 |
| DarkBlobJS                  |      0.53 |      0.53 |      0.74 |          0.5  |                 0.59 |         0.52 |       0.61 |
| DarkBlobMeanResponse        |      0.51 |      0.61 |      0.69 |          0.51 |                 0.61 |         0.64 |       0.91 |
| DarkBlobMeanSigma           |      0.56 |      0.7  |      0.84 |          0.5  |                 0.71 |         0.6  |       0.7  |
| DarkBrightRatio             |      0.51 |      0.57 |      0.89 |          0.54 |                 0.74 |         0.59 |       0.74 |
| PatchDensityCV              |      0.52 |      0.55 |      0.57 |          0.5  |                 0.54 |         0.51 |       0.54 |
| PatchEmptyFraction          |      0.51 |      0.53 |      0.56 |          0.5  |                 0.54 |         0.51 |       0.53 |

## Timing (single image, default settings)

| image                  |   rust_ms_median |   scipy_reference_ms_median |   speedup |
|:-----------------------|-----------------:|----------------------------:|----------:|
| BBBC018 512x512        |            17.39 |                      135.87 |      7.81 |
| RODARE 520x696         |            24.85 |                      144.42 |      5.81 |
| BBBC006 520x696 16-bit |            23.65 |                      157.52 |      6.66 |

64 images with 1 thread: 1.66 s; default thread pool: 0.33 s (5.0x).
