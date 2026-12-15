//! Image-level feature family built from detected blobs.
//!
//! Column names use the `Category_Measurement_ImageName[_Scale]` convention
//! with the category `DoG`.

use crate::detect::{check_input, detect_blobs, Blob};
use crate::error::{Error, Result};
use crate::params::Params;
use crate::reference::{js_distance, Reference};

/// Feature category used as the first part of every column name.
pub const CATEGORY: &str = "DoG";

/// Blob densities are reported per this many source pixels.
pub const DENSITY_AREA_PX: f64 = 10_000.0;

/// Scalar and spectral summaries of one image.
#[derive(Debug, Clone, PartialEq)]
pub struct Measurement {
    pub width: usize,
    pub height: usize,
    /// Bright-center blob counts per scale bin.
    pub bright_counts: Vec<u32>,
    /// Dark-center blob counts per scale bin.
    pub dark_counts: Vec<u32>,
    /// Bright blobs per 10,000 source pixels.
    pub bright_density: f64,
    /// Dark blobs per 10,000 source pixels.
    pub dark_density: f64,
    /// `(dark + pseudocount) / (bright + pseudocount)`; NaN when there are no blobs.
    pub dark_bright_ratio: f64,
    /// Mean absolute DoG response of bright blobs (normalised intensity units).
    pub bright_mean_response: f64,
    /// Mean absolute DoG response of dark blobs.
    pub dark_mean_response: f64,
    /// Geometric-mean blob sigma of bright blobs, in source pixels.
    pub bright_mean_sigma: f64,
    /// Geometric-mean blob sigma of dark blobs, in source pixels.
    pub dark_mean_sigma: f64,
    /// Coefficient of variation of total blob counts over the grid patches.
    pub patch_density_cv: f64,
    /// Fraction of grid patches with no blobs.
    pub patch_empty_fraction: f64,
    /// JS distance of bright scales to a reference; `None` without a reference.
    pub bright_js: Option<f64>,
    /// JS distance of dark scales to a reference; `None` without a reference.
    pub dark_js: Option<f64>,
    /// Settings the blobs were detected with.
    pub params: Params,
}

/// Per-sign running statistics.
#[derive(Default)]
struct SignTally {
    counts: Vec<u32>,
    abs_response: f64,
    log_sigma: f64,
    total: u32,
}

impl SignTally {
    fn new(n_bins: usize) -> Self {
        SignTally {
            counts: vec![0; n_bins],
            ..SignTally::default()
        }
    }

    fn add(&mut self, blob: &Blob) {
        self.counts[blob.scale_bin] += 1;
        self.abs_response += f64::from(blob.response.abs());
        self.log_sigma += blob.sigma_px.ln();
        self.total += 1;
    }

    fn mean_response(&self) -> f64 {
        if self.total == 0 {
            f64::NAN
        } else {
            self.abs_response / f64::from(self.total)
        }
    }

    fn mean_sigma(&self) -> f64 {
        if self.total == 0 {
            f64::NAN
        } else {
            (self.log_sigma / f64::from(self.total)).exp()
        }
    }
}

/// Index of the grid cell holding a source coordinate.
fn patch_index(coordinate: f64, extent: usize, grid: usize) -> usize {
    ((coordinate * grid as f64 / extent as f64) as usize).min(grid - 1)
}

impl Measurement {
    /// Summarise detected blobs. `params` must be the settings used to detect them.
    pub fn from_blobs(
        blobs: &[Blob],
        width: usize,
        height: usize,
        params: &Params,
    ) -> Result<Measurement> {
        if params.grid > width.min(height) {
            return Err(Error::InvalidParameter(
                "grid cannot have more patches than source pixels per dimension".into(),
            ));
        }
        let n_bins = params.n_bins();
        let grid = params.grid;
        let mut bright = SignTally::new(n_bins);
        let mut dark = SignTally::new(n_bins);
        let mut patches = vec![0u32; grid * grid];
        for blob in blobs {
            if blob.is_bright() {
                bright.add(blob);
            } else {
                dark.add(blob);
            }
            let row = patch_index(blob.y_px, height, grid);
            let col = patch_index(blob.x_px, width, grid);
            patches[row * grid + col] += 1;
        }

        let area = (width * height) as f64;
        let pseudocount = params.pseudocount;
        let denominator = f64::from(bright.total) + pseudocount;
        let dark_bright_ratio = if denominator > 0.0 && bright.total + dark.total > 0 {
            (f64::from(dark.total) + pseudocount) / denominator
        } else {
            f64::NAN
        };

        let patch_mean = f64::from(blobs.len() as u32) / patches.len() as f64;
        let patch_density_cv = if patch_mean > 0.0 {
            let variance = patches
                .iter()
                .map(|count| (f64::from(*count) - patch_mean).powi(2))
                .sum::<f64>()
                / patches.len() as f64;
            variance.sqrt() / patch_mean
        } else {
            f64::NAN
        };
        let empty = patches.iter().filter(|count| **count == 0).count();

        Ok(Measurement {
            width,
            height,
            bright_density: DENSITY_AREA_PX * f64::from(bright.total) / area,
            dark_density: DENSITY_AREA_PX * f64::from(dark.total) / area,
            dark_bright_ratio,
            bright_mean_response: bright.mean_response(),
            dark_mean_response: dark.mean_response(),
            bright_mean_sigma: bright.mean_sigma(),
            dark_mean_sigma: dark.mean_sigma(),
            patch_density_cv,
            patch_empty_fraction: empty as f64 / patches.len() as f64,
            bright_counts: bright.counts,
            dark_counts: dark.counts,
            bright_js: None,
            dark_js: None,
            params: params.clone(),
        })
    }

    /// Total bright-center blobs.
    pub fn bright_count(&self) -> u32 {
        self.bright_counts.iter().sum()
    }

    /// Total dark-center blobs.
    pub fn dark_count(&self) -> u32 {
        self.dark_counts.iter().sum()
    }

    /// Fill the JS columns from a reference measured with the same settings.
    pub fn with_reference(mut self, reference: &Reference) -> Result<Measurement> {
        let n_bins = self.bright_counts.len();
        if reference.bright.len() != n_bins || reference.dark.len() != n_bins {
            return Err(Error::ReferenceMismatch(format!(
                "reference has {} scale bins but the measurement has {n_bins}; \
                 use matching octaves and scales",
                reference.bright.len()
            )));
        }
        if let Some(fitted) = &reference.settings {
            if !self.params.detection_settings_match(fitted) {
                return Err(Error::ReferenceMismatch(format!(
                    "reference was fitted with detection settings {fitted:?} but \
                     the measurement uses {:?}; refit the reference or match \
                     pool, octaves, scales, sigma, threshold and edge_ratio",
                    self.params
                )));
            }
        }
        self.bright_js = Some(js_distance(&self.bright_counts, &reference.bright));
        self.dark_js = Some(js_distance(&self.dark_counts, &reference.dark));
        Ok(self)
    }

    /// The feature family as ordered `(column name, value)` pairs.
    ///
    /// `image_name` is the image name that ends every column.
    /// With `scale_columns`, per-scale counts are appended as
    /// `DoG_BrightBlobScaleCount_<image>_<bin>` (bins numbered from 1).
    pub fn columns(&self, image_name: &str, scale_columns: bool) -> Vec<(String, f64)> {
        let name = |measure: &str| format!("{CATEGORY}_{measure}_{image_name}");
        let mut columns = vec![
            (name("BrightBlobCount"), f64::from(self.bright_count())),
            (name("DarkBlobCount"), f64::from(self.dark_count())),
            (name("BrightBlobDensity"), self.bright_density),
            (name("DarkBlobDensity"), self.dark_density),
            (name("DarkBrightRatio"), self.dark_bright_ratio),
            (name("BrightBlobMeanResponse"), self.bright_mean_response),
            (name("DarkBlobMeanResponse"), self.dark_mean_response),
            (name("BrightBlobMeanSigma"), self.bright_mean_sigma),
            (name("DarkBlobMeanSigma"), self.dark_mean_sigma),
            (name("PatchDensityCV"), self.patch_density_cv),
            (name("PatchEmptyFraction"), self.patch_empty_fraction),
        ];
        if let (Some(bright), Some(dark)) = (self.bright_js, self.dark_js) {
            columns.push((name("BrightBlobJS"), bright));
            columns.push((name("DarkBlobJS"), dark));
        }
        if scale_columns {
            for (measure, counts) in [
                ("BrightBlobScaleCount", &self.bright_counts),
                ("DarkBlobScaleCount", &self.dark_counts),
            ] {
                for (bin, count) in counts.iter().enumerate() {
                    columns.push((format!("{}_{}", name(measure), bin + 1), f64::from(*count)));
                }
            }
        }
        columns
    }
}

/// Detect blobs and summarise them in one call.
pub fn measure(
    pixels: &[f32],
    width: usize,
    height: usize,
    params: &Params,
    reference: Option<&Reference>,
) -> Result<Measurement> {
    check_input(pixels, width, height, params)?;
    let blobs = detect_blobs(pixels, width, height, params)?;
    let measurement = Measurement::from_blobs(&blobs, width, height, params)?;
    match reference {
        Some(reference) => measurement.with_reference(reference),
        None => Ok(measurement),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn blob(x: f64, y: f64, response: f32, scale_bin: usize) -> Blob {
        Blob {
            x_px: x,
            y_px: y,
            sigma_px: 4.0 * 2f64.powf(scale_bin as f64 / 3.0),
            response,
            scale_bin,
        }
    }

    fn params() -> Params {
        Params {
            grid: 2,
            ..Params::default()
        }
    }

    #[test]
    fn counts_densities_and_ratio() {
        let blobs = [
            blob(10.0, 10.0, -0.02, 0),
            blob(60.0, 10.0, -0.04, 1),
            blob(60.0, 60.0, 0.03, 11),
        ];
        let m = Measurement::from_blobs(&blobs, 100, 100, &params()).unwrap();
        assert_eq!((m.bright_count(), m.dark_count()), (2, 1));
        assert_eq!(m.bright_counts[..2], [1, 1]);
        assert_eq!(m.dark_counts[11], 1);
        assert!((m.bright_density - 2.0).abs() < 1e-12);
        assert!((m.dark_density - 1.0).abs() < 1e-12);
        assert!((m.dark_bright_ratio - 1.5 / 2.5).abs() < 1e-12);
        assert!((m.bright_mean_response - 0.03).abs() < 1e-7);
        assert!((m.dark_mean_response - 0.03).abs() < 1e-7);
        assert!(m.bright_js.is_none());
    }

    #[test]
    fn ratio_edge_cases() {
        let empty = Measurement::from_blobs(&[], 100, 100, &params()).unwrap();
        assert!(empty.dark_bright_ratio.is_nan());
        assert!(empty.bright_mean_sigma.is_nan());
        assert!(empty.patch_density_cv.is_nan());
        assert_eq!(empty.patch_empty_fraction, 1.0);

        let only_dark = [blob(5.0, 5.0, 0.1, 0)];
        let raw = Params {
            pseudocount: 0.0,
            ..params()
        };
        let m = Measurement::from_blobs(&only_dark, 100, 100, &raw).unwrap();
        assert!(
            m.dark_bright_ratio.is_nan(),
            "raw ratio is missing when N=0"
        );
        let m = Measurement::from_blobs(&only_dark, 100, 100, &params()).unwrap();
        assert!((m.dark_bright_ratio - 1.5 / 0.5).abs() < 1e-12);
    }

    #[test]
    fn patch_statistics() {
        // All four blobs in the top-left patch of a 2 x 2 grid.
        let blobs = vec![blob(1.0, 1.0, -0.1, 0); 4];
        let m = Measurement::from_blobs(&blobs, 100, 100, &params()).unwrap();
        assert_eq!(m.patch_empty_fraction, 0.75);
        // counts (4,0,0,0): mean 1, population sd sqrt(3), cv sqrt(3)
        assert!((m.patch_density_cv - 3f64.sqrt()).abs() < 1e-12);
        // one blob per patch is perfectly even
        let even = [
            blob(1.0, 1.0, -0.1, 0),
            blob(99.0, 1.0, -0.1, 0),
            blob(1.0, 99.0, -0.1, 0),
            blob(99.0, 99.0, -0.1, 0),
        ];
        let m = Measurement::from_blobs(&even, 100, 100, &params()).unwrap();
        assert_eq!((m.patch_density_cv, m.patch_empty_fraction), (0.0, 0.0));
    }

    #[test]
    fn grid_larger_than_the_image_is_rejected() {
        let too_fine = Params {
            grid: 101,
            ..Params::default()
        };
        assert!(Measurement::from_blobs(&[], 100, 100, &too_fine).is_err());
    }

    #[test]
    fn columns_follow_naming_convention() {
        let m = Measurement::from_blobs(&[blob(5.0, 5.0, -0.1, 3)], 100, 100, &params()).unwrap();
        let columns = m.columns("DNA", false);
        let names: Vec<&str> = columns.iter().map(|(n, _)| n.as_str()).collect();
        assert_eq!(names.len(), 11);
        assert_eq!(names[0], "DoG_BrightBlobCount_DNA");
        assert!(names
            .iter()
            .all(|n| n.starts_with("DoG_") && n.ends_with("_DNA")));

        let with_scales = m.columns("DNA", true);
        assert_eq!(with_scales.len(), 11 + 2 * 12);
        assert_eq!(with_scales[11].0, "DoG_BrightBlobScaleCount_DNA_1");
        assert_eq!(with_scales[11 + 3].1, 1.0, "bin 4 holds the bright blob");
        assert_eq!(
            with_scales.last().unwrap().0,
            "DoG_DarkBlobScaleCount_DNA_12"
        );
    }

    #[test]
    fn reference_adds_js_columns_and_checks_bins() {
        let p = params();
        let a = Measurement::from_blobs(&[blob(5.0, 5.0, -0.1, 0)], 100, 100, &p).unwrap();
        let b = Measurement::from_blobs(
            &[blob(5.0, 5.0, -0.1, 0), blob(5.0, 5.0, -0.1, 1)],
            100,
            100,
            &p,
        )
        .unwrap();
        let reference = Reference::from_measurements(&[a.clone(), b]).unwrap();
        assert_eq!(reference.bright_images, 2);
        assert_eq!(reference.dark_images, 0);
        assert!((reference.bright[0] - 0.75).abs() < 1e-12);
        assert!((reference.bright[1] - 0.25).abs() < 1e-12);
        assert!(reference.dark.iter().all(|v| *v == 0.0));

        let m = a.clone().with_reference(&reference).unwrap();
        assert!(m.bright_js.unwrap() > 0.0);
        assert!(m.dark_js.unwrap().is_nan(), "no dark blobs on either side");
        assert_eq!(m.columns("X", false).len(), 13);

        let wrong = Reference {
            bright: vec![1.0],
            dark: vec![1.0],
            bright_images: 1,
            dark_images: 1,
            settings: None,
        };
        assert!(m.with_reference(&wrong).is_err());
        assert!(Reference::from_measurements(&[]).is_err());

        // a reference knows its settings and refuses mismatched measurements
        let other = Params {
            threshold: p.threshold * 2.0,
            ..p.clone()
        };
        assert!(other != p);
        let different =
            Measurement::from_blobs(&[blob(5.0, 5.0, -0.1, 0)], 100, 100, &other).unwrap();
        assert!(Reference::from_measurements(&[a.clone(), different]).is_err());
        let same_params = Reference {
            bright: vec![1.0; 12],
            dark: vec![1.0; 12],
            bright_images: 1,
            dark_images: 1,
            settings: Some(other),
        };
        assert!(a.clone().with_reference(&same_params).is_err());
        let opposite = Reference {
            settings: Some(p.clone()),
            ..same_params
        };
        assert!(a.clone().with_reference(&opposite).is_ok());

        // `grid` and `pseudocount` do not change detections, so they may differ
        let wider_grid = Params {
            grid: p.grid + 1,
            ..p.clone()
        };
        let grid_reference = Reference {
            settings: Some(wider_grid),
            ..opposite.clone()
        };
        assert!(a.clone().with_reference(&grid_reference).is_ok());
    }
}
