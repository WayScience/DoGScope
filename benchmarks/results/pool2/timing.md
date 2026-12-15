## Timing (single image, default settings)

| image                  |   rust_ms_median |   scipy_reference_ms_median |   speedup |
|:-----------------------|-----------------:|----------------------------:|----------:|
| BBBC018 512x512        |            17.39 |                      135.87 |      7.81 |
| RODARE 520x696         |            24.85 |                      144.42 |      5.81 |
| BBBC006 520x696 16-bit |            23.65 |                      157.52 |      6.66 |

64 images with 1 thread: 1.66 s; default thread pool: 0.33 s (5.0x).
