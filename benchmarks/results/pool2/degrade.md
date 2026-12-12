## Degradation of in-focus images (BBBC018, RODARE 3001)

Direction-free AUC of clean vs degraded copies of the same held-out images (mean over channels). JS columns use a reference fitted on disjoint images of the same channel.

### BBBC018

| feature                     | blur_s1 | blur_s2 | blur_s4 | clipped_p90 | half_field_blur_s4 | noise_x0.5 | noise_x1 |
| :-------------------------- | ------: | ------: | ------: | ----------: | -----------------: | ---------: | -------: |
| Baseline_LaplacianVariance  |       1 |       1 |       1 |        0.97 |               0.89 |       0.95 |     0.98 |
| Baseline_NormalizedVariance |    0.58 |    0.65 |    0.78 |        0.96 |               0.67 |       0.62 |     0.77 |
| BrightBlobCount             |    0.59 |    0.68 |    0.72 |        0.84 |               0.66 |       0.53 |     0.55 |
| BrightBlobDensity           |    0.59 |    0.68 |    0.72 |        0.84 |               0.66 |       0.53 |     0.55 |
| BrightBlobJS                |    0.57 |     0.6 |    0.53 |         0.6 |               0.59 |       0.51 |     0.56 |
| BrightBlobMeanResponse      |    0.57 |    0.58 |     0.6 |        0.65 |               0.59 |       0.63 |     0.75 |
| BrightBlobMeanSigma         |    0.52 |     0.6 |     0.6 |        0.77 |               0.55 |       0.54 |     0.57 |
| DarkBlobCount               |    0.57 |    0.63 |    0.61 |        0.72 |               0.57 |       0.53 |     0.55 |
| DarkBlobDensity             |    0.57 |    0.63 |    0.61 |        0.72 |               0.57 |       0.53 |     0.55 |
| DarkBlobJS                  |    0.55 |    0.54 |    0.61 |        0.68 |               0.52 |       0.53 |     0.57 |
| DarkBlobMeanResponse        |    0.65 |    0.69 |    0.66 |        0.69 |               0.54 |       0.67 |     0.77 |
| DarkBlobMeanSigma           |    0.58 |    0.64 |    0.65 |        0.62 |               0.58 |        0.6 |     0.69 |
| DarkBrightRatio             |    0.51 |    0.52 |    0.61 |        0.55 |               0.57 |       0.59 |     0.62 |
| PatchDensityCV              |    0.56 |     0.6 |     0.6 |        0.77 |               0.55 |       0.56 |     0.61 |
| PatchEmptyFraction          |    0.55 |    0.57 |    0.57 |        0.78 |               0.53 |       0.53 |     0.59 |

### RODARE3001

| feature                     | blur_s1 | blur_s2 | blur_s4 | clipped_p90 | half_field_blur_s4 | noise_x0.5 | noise_x1 |
| :-------------------------- | ------: | ------: | ------: | ----------: | -----------------: | ---------: | -------: |
| Baseline_LaplacianVariance  |    0.99 |       1 |       1 |        0.95 |               0.84 |          1 |        1 |
| Baseline_NormalizedVariance |    0.65 |     0.8 |     0.9 |        0.96 |               0.76 |       0.79 |     0.93 |
| BrightBlobCount             |    0.56 |    0.66 |     0.7 |        0.78 |               0.62 |       0.51 |     0.53 |
| BrightBlobDensity           |    0.56 |    0.66 |     0.7 |        0.78 |               0.62 |       0.51 |     0.53 |
| BrightBlobJS                |    0.52 |    0.52 |    0.75 |         0.8 |               0.65 |       0.51 |     0.52 |
| BrightBlobMeanResponse      |    0.58 |    0.53 |    0.77 |         0.9 |                0.7 |       0.86 |     0.95 |
| BrightBlobMeanSigma         |    0.57 |    0.72 |    0.77 |        0.79 |                0.7 |       0.51 |     0.59 |
| DarkBlobCount               |    0.55 |    0.66 |    0.68 |         0.7 |                0.6 |       0.55 |     0.65 |
| DarkBlobDensity             |    0.55 |    0.66 |    0.68 |         0.7 |                0.6 |       0.55 |     0.65 |
| DarkBlobJS                  |    0.52 |    0.51 |    0.71 |        0.66 |               0.59 |       0.52 |     0.62 |
| DarkBlobMeanResponse        |    0.59 |    0.61 |    0.73 |        0.82 |               0.59 |       0.83 |     0.96 |
| DarkBlobMeanSigma           |    0.57 |    0.71 |    0.83 |        0.76 |                0.7 |       0.62 |     0.75 |
| DarkBrightRatio             |    0.52 |    0.56 |    0.89 |        0.87 |               0.75 |       0.61 |     0.77 |
| PatchDensityCV              |    0.52 |    0.54 |    0.58 |        0.71 |               0.54 |       0.52 |     0.61 |
| PatchEmptyFraction          |    0.51 |    0.54 |    0.59 |        0.71 |               0.55 |       0.54 |     0.69 |
