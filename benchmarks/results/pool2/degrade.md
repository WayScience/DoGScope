## Degradation of in-focus images (BBBC018, RODARE 3001)

Direction-free AUC of clean vs degraded copies of the same held-out images (mean over channels). JS columns use a reference fitted on disjoint images of the same channel.

### BBBC018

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

### RODARE3001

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
