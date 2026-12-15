## Timing (single image, default settings)

| image                  | rust_ms_median | scipy_reference_ms_median | speedup |
| :--------------------- | -------------: | ------------------------: | ------: |
| BBBC018 512x512        |          17.59 |                    123.85 |    7.04 |
| RODARE 520x696         |          23.15 |                    143.68 |    6.21 |
| BBBC006 520x696 16-bit |          23.73 |                    158.03 |    6.66 |

64 images with 1 thread: 1.62 s; default thread pool: 0.22 s (7.3x).
