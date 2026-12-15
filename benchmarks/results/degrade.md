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
