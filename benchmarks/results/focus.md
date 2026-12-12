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
