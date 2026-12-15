## BBBC006 focus (32 fields x 34 planes, 1088 images)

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
