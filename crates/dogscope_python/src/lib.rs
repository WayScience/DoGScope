//! Python bindings for dogscope.
//!
//! This crate exposes the routines from `dogscope_core` to Python as the
//! native extension module `dogscope._native`. Keep this layer thin: convert
//! types, call into the core crate, and let the heavy lifting happen in pure
//! Rust. The GIL is released while the core runs, so Python threads can
//! measure different images in parallel.

use dogscope_core::{Blob, Params, Reference};
use numpy::{PyArray1, PyReadonlyArray2, PyUntypedArrayMethods};
use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;
use pyo3::types::{PyDict, PyList};

/// Names accepted in a settings dict, in `Params` field order.
const SETTING_NAMES: [&str; 8] = [
    "pool",
    "sigma",
    "octaves",
    "scales",
    "threshold",
    "edge_ratio",
    "grid",
    "pseudocount",
];

/// Read a settings dict over the core's defaults, rejecting unknown keys.
fn params_from(settings: Option<&Bound<'_, PyDict>>) -> PyResult<Params> {
    let mut params = Params::default();
    let Some(settings) = settings else {
        return Ok(params);
    };
    for key in settings.keys() {
        let key: String = key.extract()?;
        if !SETTING_NAMES.contains(&key.as_str()) {
            return Err(PyValueError::new_err(format!(
                "unknown setting {key:?}; expected one of {SETTING_NAMES:?}"
            )));
        }
    }
    let get = |name: &str| settings.get_item(name);
    if let Some(value) = get("pool")? {
        params.pool = value.extract()?;
    }
    if let Some(value) = get("sigma")? {
        params.sigma = value.extract()?;
    }
    if let Some(value) = get("octaves")? {
        params.octaves = value.extract()?;
    }
    if let Some(value) = get("scales")? {
        params.scales = value.extract()?;
    }
    if let Some(value) = get("threshold")? {
        params.threshold = value.extract()?;
    }
    if let Some(value) = get("edge_ratio")? {
        params.edge_ratio = value.extract()?;
    }
    if let Some(value) = get("grid")? {
        params.grid = value.extract()?;
    }
    if let Some(value) = get("pseudocount")? {
        params.pseudocount = value.extract()?;
    }
    Ok(params)
}

fn value_error<E: std::fmt::Display>(error: E) -> PyErr {
    PyValueError::new_err(error.to_string())
}

/// View a 2D float32 array as a contiguous slice plus `(width, height)`.
fn pixels<'a>(image: &'a PyReadonlyArray2<'_, f32>) -> PyResult<(&'a [f32], usize, usize)> {
    let [height, width] = *image.shape() else {
        return Err(PyValueError::new_err("image must be 2D"));
    };
    let slice = image
        .as_slice()
        .map_err(|_| PyValueError::new_err("image must be C-contiguous"))?;
    Ok((slice, width, height))
}

/// The core's default settings as a dict.
#[pyfunction]
fn default_params(py: Python<'_>) -> PyResult<Bound<'_, PyDict>> {
    let defaults = Params::default();
    let dict = PyDict::new(py);
    dict.set_item("pool", defaults.pool)?;
    dict.set_item("sigma", defaults.sigma)?;
    dict.set_item("octaves", defaults.octaves)?;
    dict.set_item("scales", defaults.scales)?;
    dict.set_item("threshold", defaults.threshold)?;
    dict.set_item("edge_ratio", defaults.edge_ratio)?;
    dict.set_item("grid", defaults.grid)?;
    dict.set_item("pseudocount", defaults.pseudocount)?;
    Ok(dict)
}

/// Detect signed DoG blobs; returns a dict of equal-length NumPy arrays.
///
/// `settings` may hold `pool`, `sigma`, `octaves`, `scales`, `threshold` and
/// `edge_ratio`; anything omitted takes the core default.
#[pyfunction]
#[pyo3(signature = (image, settings=None))]
fn detect_blobs<'py>(
    py: Python<'py>,
    image: PyReadonlyArray2<'py, f32>,
    settings: Option<&Bound<'py, PyDict>>,
) -> PyResult<Bound<'py, PyDict>> {
    let params = params_from(settings)?;
    let (slice, width, height) = pixels(&image)?;
    let blobs: Vec<Blob> = py
        .detach(|| dogscope_core::detect_blobs(slice, width, height, &params))
        .map_err(value_error)?;

    let dict = PyDict::new(py);
    dict.set_item(
        "x_px",
        PyArray1::from_iter(py, blobs.iter().map(|blob| blob.x_px)),
    )?;
    dict.set_item(
        "y_px",
        PyArray1::from_iter(py, blobs.iter().map(|blob| blob.y_px)),
    )?;
    dict.set_item(
        "sigma_px",
        PyArray1::from_iter(py, blobs.iter().map(|blob| blob.sigma_px)),
    )?;
    dict.set_item(
        "response",
        PyArray1::from_iter(py, blobs.iter().map(|blob| blob.response)),
    )?;
    dict.set_item(
        "scale_bin",
        PyArray1::from_iter(py, blobs.iter().map(|blob| blob.scale_bin as u32)),
    )?;
    Ok(dict)
}

/// Measure the feature family for one image.
///
/// Returns a dict with `columns` (ordered `(name, value)` pairs) and the
/// per-sign scale counts `bright_counts` and `dark_counts`.
/// `settings` accepts every name in `default_params()`. `reference` is an
/// optional `(bright, dark)` pair of scale probabilities.
#[pyfunction]
#[pyo3(signature = (image, name, scale_columns=false, reference=None, settings=None))]
fn measure<'py>(
    py: Python<'py>,
    image: PyReadonlyArray2<'py, f32>,
    name: &str,
    scale_columns: bool,
    reference: Option<(Vec<f64>, Vec<f64>)>,
    settings: Option<&Bound<'py, PyDict>>,
) -> PyResult<Bound<'py, PyDict>> {
    let params = params_from(settings)?;
    let reference = reference.map(|(bright, dark)| Reference {
        bright,
        dark,
        bright_images: 0,
        dark_images: 0,
        settings: None,
    });
    let (slice, width, height) = pixels(&image)?;
    let measurement = py
        .detach(|| dogscope_core::measure(slice, width, height, &params, reference.as_ref()))
        .map_err(value_error)?;

    let columns = PyList::empty(py);
    for (column, value) in measurement.columns(name, scale_columns) {
        columns.append((column, value))?;
    }
    let dict = PyDict::new(py);
    dict.set_item("columns", columns)?;
    dict.set_item("bright_counts", measurement.bright_counts.clone())?;
    dict.set_item("dark_counts", measurement.dark_counts.clone())?;
    Ok(dict)
}

/// Average per-image scale counts into reference probabilities.
///
/// Returns `(bright, dark, bright_images, dark_images)`.
#[pyfunction]
#[allow(clippy::type_complexity)]
fn build_reference(
    counts: Vec<(Vec<u32>, Vec<u32>)>,
) -> PyResult<(Vec<f64>, Vec<f64>, usize, usize)> {
    let pairs: Vec<(&[u32], &[u32])> = counts
        .iter()
        .map(|(bright, dark)| (bright.as_slice(), dark.as_slice()))
        .collect();
    let reference = Reference::from_counts(&pairs).map_err(value_error)?;
    Ok((
        reference.bright,
        reference.dark,
        reference.bright_images,
        reference.dark_images,
    ))
}

/// Base-2 Jensen-Shannon distance between scale counts and probabilities.
#[pyfunction]
fn js_distance(counts: Vec<u32>, probabilities: Vec<f64>) -> PyResult<f64> {
    if counts.len() != probabilities.len() {
        return Err(PyValueError::new_err(
            "counts and probabilities must have the same length",
        ));
    }
    Ok(dogscope_core::js_distance(&counts, &probabilities))
}

/// The native extension module: `dogscope._native`.
#[pymodule]
fn _native(module: &Bound<'_, PyModule>) -> PyResult<()> {
    module.add_function(wrap_pyfunction!(default_params, module)?)?;
    module.add_function(wrap_pyfunction!(detect_blobs, module)?)?;
    module.add_function(wrap_pyfunction!(measure, module)?)?;
    module.add_function(wrap_pyfunction!(build_reference, module)?)?;
    module.add_function(wrap_pyfunction!(js_distance, module)?)?;
    Ok(())
}
