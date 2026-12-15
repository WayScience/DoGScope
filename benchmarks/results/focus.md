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
