## Timing (single image, default settings)

| image                  | rust_ms_median | scipy_reference_ms_median | speedup |
| :--------------------- | -------------: | ------------------------: | ------: |
| BBBC018 512x512        |          24.83 |                    181.77 |    7.32 |
| RODARE 520x696         |          33.02 |                    199.01 |    6.03 |
| BBBC006 520x696 16-bit |          31.21 |                    207.27 |    6.64 |

64 images with 1 thread: 2.11 s; default thread pool: 0.24 s (8.9x).
