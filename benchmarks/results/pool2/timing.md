## Timing (single image, pool=2)

| image                  |   rust_ms_median |   scipy_reference_ms_median |   speedup |
|:-----------------------|-----------------:|----------------------------:|----------:|
| BBBC018 512x512        |            13.78 |                       52.89 |      3.84 |
| RODARE 520x696         |             9.03 |                       39.69 |      4.4  |
| BBBC006 520x696 16-bit |            15.28 |                       47.75 |      3.12 |

64 images with 1 thread: 0.85 s; default thread pool: 0.18 s (4.7x).
