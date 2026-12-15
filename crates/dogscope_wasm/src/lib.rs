//! WebAssembly bindings for dogscope.
//!
//! Every function takes a `Float32Array` of row-major pixels plus the image
//! size, and a JSON options string, and returns JSON text. NaN values are
//! encoded as `null`. Dimensions arrive as `f64` so that fractional or oversized
//! JavaScript numbers can be rejected instead of silently coerced.

use dogscope_core::{Params, Reference};
use serde::Deserialize;
use wasm_bindgen::prelude::*;

/// Options accepted by [`measure`] and [`detect_blobs`]. Missing fields take
/// the core defaults; unknown fields are rejected.
#[derive(Deserialize, Default)]
#[serde(deny_unknown_fields)]
struct Options {
    pool: Option<f64>,
    sigma: Option<f64>,
    octaves: Option<usize>,
    scales: Option<usize>,
    threshold: Option<f64>,
    edge_ratio: Option<f64>,
    grid: Option<usize>,
    pseudocount: Option<f64>,
    /// Image name that ends every column (default `Image`).
    name: Option<String>,
    /// Emit per-scale count columns.
    #[serde(default)]
    scale_columns: bool,
    /// Scale probabilities for the JS columns.
    reference: Option<ReferenceOptions>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct ReferenceOptions {
    bright: Vec<f64>,
    dark: Vec<f64>,
}

impl Options {
    fn params(&self) -> Params {
        let defaults = Params::default();
        Params {
            pool: self.pool.unwrap_or(defaults.pool),
            sigma: self.sigma.unwrap_or(defaults.sigma),
            octaves: self.octaves.unwrap_or(defaults.octaves),
            scales: self.scales.unwrap_or(defaults.scales),
            threshold: self.threshold.unwrap_or(defaults.threshold),
            edge_ratio: self.edge_ratio.unwrap_or(defaults.edge_ratio),
            grid: self.grid.unwrap_or(defaults.grid),
            pseudocount: self.pseudocount.unwrap_or(defaults.pseudocount),
        }
    }
}

fn error(message: impl std::fmt::Display) -> JsError {
    JsError::new(&message.to_string())
}

/// Parse the options JSON, requiring an object (or an empty string).
fn parse_options(text: &str) -> Result<Options, JsError> {
    if text.trim().is_empty() {
        return Ok(Options::default());
    }
    let value: serde_json::Value = serde_json::from_str(text).map_err(error)?;
    if !value.is_object() {
        return Err(error("options must be a JSON object"));
    }
    serde_json::from_value(value).map_err(error)
}

/// Validate a JavaScript dimension and return it as `usize`.
fn dimension(value: f64, label: &str) -> Result<usize, JsError> {
    if !value.is_finite() || value < 1.0 || value.fract() != 0.0 || value > f64::from(u32::MAX) {
        return Err(error(format!(
            "{label} must be a positive integer, got {value}"
        )));
    }
    Ok(value as usize)
}

/// Check `width * height` against the payload length before any kernel runs.
fn checked_size(pixels: &[f32], width: f64, height: f64) -> Result<(usize, usize), JsError> {
    let (width, height) = (dimension(width, "width")?, dimension(height, "height")?);
    let expected = width
        .checked_mul(height)
        .ok_or_else(|| error("image dimensions overflow"))?;
    if pixels.len() != expected {
        return Err(error(format!(
            "pixel buffer has {} values but width * height is {expected}",
            pixels.len()
        )));
    }
    Ok((width, height))
}

/// JSON number, with NaN and infinities as `null`.
fn number(value: f64) -> serde_json::Value {
    serde_json::Number::from_f64(value).map_or(serde_json::Value::Null, Into::into)
}

/// Measure the feature family.
///
/// Returns `{"columns": [[name, value], ...], "bright_counts": [...],
/// "dark_counts": [...]}`.
#[wasm_bindgen]
pub fn measure(
    pixels: &[f32],
    width: f64,
    height: f64,
    options_json: &str,
) -> Result<String, JsError> {
    let (width, height) = checked_size(pixels, width, height)?;
    let options = parse_options(options_json)?;
    let params = options.params();
    let reference = options.reference.as_ref().map(|r| Reference {
        bright: r.bright.clone(),
        dark: r.dark.clone(),
        bright_images: 0,
        dark_images: 0,
        settings: None,
    });
    let measurement = dogscope_core::measure(pixels, width, height, &params, reference.as_ref())
        .map_err(error)?;
    let name = options.name.as_deref().unwrap_or("Image");
    let columns: Vec<serde_json::Value> = measurement
        .columns(name, options.scale_columns)
        .into_iter()
        .map(|(column, value)| serde_json::json!([column, number(value)]))
        .collect();
    serde_json::to_string(&serde_json::json!({
        "columns": columns,
        "bright_counts": measurement.bright_counts,
        "dark_counts": measurement.dark_counts,
    }))
    .map_err(error)
}

/// Detect blobs. Returns a flat `Float64Array` with five values per blob:
/// `x_px, y_px, sigma_px, response, scale_bin`.
#[wasm_bindgen]
pub fn detect_blobs(
    pixels: &[f32],
    width: f64,
    height: f64,
    options_json: &str,
) -> Result<Vec<f64>, JsError> {
    let (width, height) = checked_size(pixels, width, height)?;
    let params = parse_options(options_json)?.params();
    let blobs = dogscope_core::detect_blobs(pixels, width, height, &params).map_err(error)?;
    let mut flat = Vec::with_capacity(blobs.len() * 5);
    for blob in &blobs {
        flat.extend_from_slice(&[
            blob.x_px,
            blob.y_px,
            blob.sigma_px,
            f64::from(blob.response),
            blob.scale_bin as f64,
        ]);
    }
    Ok(flat)
}

/// The core default settings as JSON.
#[wasm_bindgen]
pub fn default_params() -> String {
    let p = Params::default();
    serde_json::json!({
        "pool": p.pool, "sigma": p.sigma, "octaves": p.octaves, "scales": p.scales,
        "threshold": p.threshold, "edge_ratio": p.edge_ratio, "grid": p.grid,
        "pseudocount": p.pseudocount,
    })
    .to_string()
}

/// Package version.
#[wasm_bindgen]
pub fn version() -> String {
    env!("CARGO_PKG_VERSION").to_string()
}
