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
