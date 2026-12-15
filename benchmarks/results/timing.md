## Timing (single image, pool=1)

| image                  |   rust_ms_median |   scipy_reference_ms_median |   speedup |
|:-----------------------|-----------------:|----------------------------:|----------:|
| BBBC018 512x512        |            18    |                      130.93 |      7.27 |
| RODARE 520x696         |            24.69 |                      149.9  |      6.07 |
| BBBC006 520x696 16-bit |            22.91 |                      151.93 |      6.63 |

64 images with 1 thread: 1.55 s; default thread pool: 0.29 s (5.4x).
