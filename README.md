# dogscope

Whole-image difference-of-Gaussians (DoG) blob features for image quality control, as a table of per-image columns.

dogscope finds bright-centered and dark-centered blobs at several scales in a whole image, then summarises them as a small family of `DoG_*` image-level columns. The output is plain tabular data: one row per image, with columns named `DoG_<Measure>_<ImageName>`. Note that `<ImageName>` is a channel suffix you choose (for example `DNA`), not an image identifier, and the Python functions return plain dicts without row keys, so keep your own join key (well, site, or filename) when you call `measure_batch`. The `table` CLI command adds `ImageNumber` and `FileName_<name>` columns: `ImageNumber` counts rows within one run and `FileName_<name>` holds only the basename, so neither is guaranteed unique across a run with `a/x.tif,b/x.tif`; for joining, keep a unique key of your own that maps back to the inputs. The goal is to flag fields of view with a problem (out of focus, wrong cell size or density, uneven coverage) before single-cell profiling.

The core is Rust. It is exposed to Python (PyO3, one wheel per platform for Python 3.11 and newer) and to WebAssembly. The same Rust code runs in all three, and tests check that they agree.

## Quick start

```python
import dogscope as d

# one channel; the name ends every column
columns = d.measure_image(dna_image, "DNA")
# {'DoG_BrightBlobCount_DNA': 87.0, 'DoG_BrightBlobMeanSigma_DNA': 4.6, ...}

# several channels of one field of view
columns = d.measure({"DNA": dna, "Actin": actin})

# many fields of view, in parallel threads (the GIL is released)
rows = d.measure_batch([{"DNA": img} for img in images])
```

From the command line (`.npy` images, or TIFF with `pip install "dogscope[io]"`):

```sh
dogscope measure field.tif --name DNA
dogscope fit_reference --images "good/*.tif" --output dna_reference.json
dogscope table --images "plate/*.tif" --name DNA --reference dna_reference.json --output Image_DoG.parquet
```

## The feature family

All columns are `DoG_<Measure>_<ImageName>`. Missing values (for example a ratio when an image has no blobs) are `nan` in Python and `null` in JSON and WebAssembly output.

| Measure                                                                    | Meaning                                                                                                           |
| -------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------- |
| `BrightBlobCount`, `DarkBlobCount`                                         | Blobs with a locally bright or dark center                                                                        |
| `BrightBlobDensity`, `DarkBlobDensity`                                     | The same, per 10,000 source pixels                                                                                |
| `DarkBrightRatio`                                                          | `(dark + pseudocount) / (bright + pseudocount)`, with `pseudocount` 0.5 by default; `nan` when there are no blobs |
| `BrightBlobMeanResponse`, `DarkBlobMeanResponse`                           | Mean absolute DoG response (contrast of the blobs)                                                                |
| `BrightBlobMeanSigma`, `DarkBlobMeanSigma`                                 | Geometric-mean blob size, in source pixels                                                                        |
| `PatchDensityCV`                                                           | Coefficient of variation of blob counts over a grid of patches (4 x 4 by default, configurable via `grid`)        |
| `PatchEmptyFraction`                                                       | Fraction of grid patches with no blobs (same patch grid as `PatchDensityCV`)                                      |
| `DoG_BrightBlobJS_<name>`, `DoG_DarkBlobJS_<name>`                         | Only with a reference: Jensen-Shannon distance (0 to 1) between this image's blob-scale histogram and a reference |
| `DoG_BrightBlobScaleCount_<name>_<n>`, `DoG_DarkBlobScaleCount_<name>_<n>` | Only with `scale_columns=True`: counts per scale bin, `n` from 1                                                  |

![DoG detections on a BBBC006 field out of focus and in focus, and on a BBBC018 image before and after half-field blur](https://wayscience.github.io/DoGScope/_static/figures/dogscope_montage.png)

Intensities are clipped at each image's own 0.5th and 99.5th percentiles, then standardized by subtracting the median and dividing by the root-mean-square deviation of the clipped values, so the results do not depend on the camera's units, offset or gain. Very sparse images are a limit of this bounding: when bright objects cover under about 0.5% of pixels the clip can flatten the image to zeros, and just above that boundary values grow very large. A power-of-two gain changes nothing at all.

### How blobs are found

The detector is the scale-space extrema stage of the Scale-Invariant Feature Transform (SIFT) of Lowe ([1999](https://doi.org/10.1109/ICCV.1999.790410); [2004](https://doi.org/10.1023/B:VISI.0000029664.99615.94)), applied to a whole image. dogscope keeps the sign of each extremum, and leaves out the parts of SIFT that build keypoint descriptors: sub-pixel refinement, orientation assignment and descriptors are not used.

1. Clip intensities at the image's own 0.5th and 99.5th intensity percentiles, then standardise: subtract the median and divide by the root-mean-square deviation of the clipped values. This bounding keeps gain changes and stray saturated pixels from dominating. Very sparse images deserve care: when fewer than about 0.5% of pixels differ from the background, clipping can flatten the whole image to zeros, and just above that boundary values grow very large.
1. Optionally area-average down by `pool` (default 1, no pooling).
1. Build a SIFT-style pyramid (Lowe 2004, section 3): 4 octaves of 3 Gaussian intervals, starting at sigma 1.6, halving the image each octave.
1. Take differences of neighbouring Gaussian images, coarser minus finer, so a bright center gives a negative response.
1. Keep 26-neighbour extrema (in space and scale) with `|response| >= 0.05` (in units of the clipped image's root-mean-square deviation from its median) that pass SIFT's edge test (Lowe 2004, section 4; curvature ratio 10).

The image must be large enough for the octaves: its shortest pooled side must be at least `5 * 2**(octaves - 1)` pixels (40 at the defaults). Smaller images raise a `ValueError` that says so.

### References and the JS columns

`fit_reference` averages the blob-scale histograms of images you consider acceptable, one channel at a time, and saves them as JSON. Later images get a JS distance to that reference. A reference is tied to its detection settings; mixing them raises an error. Fit the reference on images that are not the ones you score.

## Benchmarks on public data

Everything below uses public data only, downloaded on demand and never redistributed: [BBBC006](https://bbbc.broadinstitute.org/BBBC006) (out-of-focus U2OS z-stacks, copyright waived), [BBBC018](https://bbbc.broadinstitute.org/BBBC018) (HT29, CC BY-NC-SA 3.0) and [RODARE 3001](https://rodare.hzdr.de/record/3001) (HeLa, CC-BY-4.0). Run them with `uv run poe benchmark`; results are parquet tables in `benchmarks/results/`, read with `pandas.read_parquet`. Detail, figures and caveats: [docs/src/benchmarks.md](docs/src/benchmarks.md).

- **Real defocus (BBBC006, 32 fields x 34 planes, expert labels).** Separating in-focus from out-of-focus planes, `BrightBlobMeanSigma` reaches AUC 0.94 across fields, against 0.86 for the Laplacian-variance and normalised-variance baselines (within a field: 0.96 against 0.95). `BrightBlobJS` needs a reference fitted on other fields, so it is scored on 16 held-out fields. There it is no better than Laplacian variance across fields (0.87 against 0.90) and better within a field (0.98 against 0.96). The benchmarks page has the matched comparison.
- **Synthetic blur, noise and clipping (BBBC018, RODARE).** For mild blur, noise and clipping, plain Laplacian variance is the better detector (AUC near 1.0 at blur sigma 1). The DoG scale features (`MeanSigma`, `JS`) catch blur of sigma 4 (AUC 0.96 to 1.0) and mostly sigma 2 (0.7 to 1.0, JS columns 0.79 to 0.97). On half-field blur the best DoG feature ties Laplacian variance on BBBC018 and beats it on RODARE (0.94 against 0.84). Sigma-1 blur is not detected reliably (up to 0.8 on RODARE; about 0.6 on BBBC018, where chance is about 0.56).
- **Cell density is mixed in.** Blob counts follow the dataset's own nucleus counts (Spearman 0.88 at focus), so counts partly measure biology. Blob size and the JS distance are the cleaner quality signals.
- **Speed.** About 18 to 24 ms per 520 x 696 image on one core, roughly 6 to 7 times faster than an equivalent NumPy/SciPy implementation, and about 7 times faster again with a thread pool.

Treat dogscope as a complement to a sharpness metric, not a replacement.

## Known limits

- Blob counts depend on cell density and on the threshold. Compare like with like (same stain, magnification, pixel size), and use a reference per channel.
- Because of the percentile rescaling, the brightest 0.5% of pixels are clipped. Very bright, saturated objects can become flat-topped and lose their center extremum.
- `pool=1` is the default because it was better overall on 500 to 700 px images (see the `pool=2` comparison in the benchmarks page, where dark-blob features were better). For much larger images, `pool=2` is faster and favours larger structures; check it on your data.
- Settings change what is detected. Defaults were checked on 520 x 696 fluorescence nuclei and actin, not on every stain.

## Python and Rust setup

Requires Python 3.11 or newer and, to build from source, Rust.

```sh
uv sync
uv run maturin develop --release   # build the native extension into the environment
uv run pytest                       # Python tests
cargo test                          # Rust unit tests
uv run poe wasm-test                # build WebAssembly and replay Python fixtures in Node
```

Layout:

- `crates/dogscope_core`: plain Rust, no dependencies, unit tested.
- `crates/dogscope_python`: PyO3 binding, imported as `dogscope._native`. Releases the GIL.
- `crates/dogscope_wasm`: wasm-bindgen binding. Takes a `Float32Array`, image size and a JSON options string; returns JSON (`null` for missing values).
- `src/dogscope`: the Python API and CLI.
- `benchmarks/`: public-data benchmark scripts and results.

### WebAssembly

```sh
cargo build --release --target wasm32-unknown-unknown -p dogscope_wasm
wasm-bindgen --target web --out-dir pkg --out-name dogscope target/wasm32-unknown-unknown/release/dogscope_wasm.wasm   # browsers
wasm-bindgen --target nodejs --out-dir target/wasm-node --out-name dogscope target/wasm32-unknown-unknown/release/dogscope_wasm.wasm   # Node
```

```js
const result = JSON.parse(measure(pixels /* Float32Array */, width, height, '{"name":"DNA"}'));
// result.columns: [["DoG_BrightBlobCount_DNA", 87], ...]
```

The release `.wasm` is about 230 KB.

## Using dogscope from cp-anywhere

dogscope is meant to be an optional dependency (for example an extra named `dogscope`). Call it only where an image table is being built:

```python
try:
    import dogscope
except ImportError:  # extra not installed
    dogscope = None

if dogscope is not None:
    image_row.update(dogscope.measure({"DNA": dna, "Actin": actin}, references=refs))
```

The package imports without the compiled extension; only calling a function needs it.

## Verification

Hypothesis property tests, a Rust-versus-SciPy parity suite, and a WebAssembly-versus-Python parity suite are described, with their limits, in [the verification inventory](https://github.com/WayScience/DoGScope/blob/main/verification/README.md). They do not prove the whole package correct.

## Citation

Please cite dogscope using `CITATION.cff` (GitHub's "Cite this repository" reads it). Because the detector follows SIFT, please also cite:

- D. G. Lowe, "Distinctive image features from scale-invariant keypoints," International Journal of Computer Vision 60(2), 91-110, 2004. doi:[10.1023/B:VISI.0000029664.99615.94](https://doi.org/10.1023/B:VISI.0000029664.99615.94)
- D. G. Lowe, "Object recognition from local scale-invariant features," Proceedings of the Seventh IEEE International Conference on Computer Vision, 1150-1157, 1999. doi:[10.1109/ICCV.1999.790410](https://doi.org/10.1109/ICCV.1999.790410)

The benchmark data are cited as: Ljosa et al., Nature Methods 9(7), 637, 2012, doi:[10.1038/nmeth.2083](https://doi.org/10.1038/nmeth.2083) (BBBC006, BBBC018); De et al., HeLaCytoNuc, doi:[10.14278/rodare.3001](https://doi.org/10.14278/rodare.3001) with its acquisition described in Rämö et al., BMC Genomics 15, 1162, 2014, doi:[10.1186/1471-2164-15-1162](https://doi.org/10.1186/1471-2164-15-1162).
