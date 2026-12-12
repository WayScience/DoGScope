## BBBC006 focus (32 fields x 34 planes, 1088 images)

AUC is direction-free (0.5 = no separation, 1 = perfect) for in-focus (z 11-23) vs out-of-focus. *Within-field* compares planes of the same field; the JS rows use a reference fitted on other fields and are oriented so that a larger distance means out of focus.

| feature                        | higher_when_in_focus | pooled_auc | within_field_auc_mean | within_field_auc_min | spearman_vs_abs_z_offset |
| :----------------------------- | :------------------- | ---------: | --------------------: | -------------------: | -----------------------: |
| BrightBlobCount                | True                 |      0.699 |                  0.92 |                0.529 |                   -0.383 |
| DarkBlobCount                  | True                 |      0.812 |                 0.922 |                0.515 |                    -0.56 |
| BrightBlobDensity              | True                 |      0.699 |                  0.92 |                0.529 |                   -0.383 |
| DarkBlobDensity                | True                 |      0.812 |                 0.922 |                0.515 |                    -0.56 |
| DarkBrightRatio                | True                 |      0.859 |                 0.902 |                 0.52 |                   -0.612 |
| BrightBlobMeanResponse         | True                 |      0.819 |                  0.93 |                0.571 |                   -0.609 |
| DarkBlobMeanResponse           | True                 |      0.562 |                 0.747 |                0.531 |                   -0.122 |
| BrightBlobMeanSigma            | False                |      0.896 |                 0.938 |                0.687 |                    0.706 |
| DarkBlobMeanSigma              | False                |      0.914 |                 0.947 |                0.661 |                    0.674 |
| PatchDensityCV                 | True                 |      0.574 |                 0.804 |                0.505 |                   -0.105 |
| PatchEmptyFraction             | True                 |       0.51 |                 0.567 |                  0.5 |                   -0.013 |
| Baseline_LaplacianVariance     | True                 |      0.859 |                 0.951 |                0.718 |                   -0.584 |
| Baseline_NormalizedVariance    | True                 |      0.857 |                 0.944 |                0.692 |                   -0.641 |
| BrightBlobJS (held-out fields) | False                |      0.812 |                 0.894 |                0.769 |                    0.599 |
| DarkBlobJS (held-out fields)   | False                |      0.897 |                 0.948 |                  0.8 |                    0.631 |

Spearman(BrightBlobCount, dataset nucleus count) at z=16: 0.958 over 32 fields.
