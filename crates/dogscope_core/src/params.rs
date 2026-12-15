//! Measurement settings.

use crate::error::{Error, Result};

impl Params {
    /// `true` when both settings find the same blobs: the six detection fields
    /// match. `grid` and `pseudocount` only change the summarised output, so
    /// they may differ.
    pub fn detection_settings_match(&self, other: &Params) -> bool {
        self.pool == other.pool
            && self.sigma == other.sigma
            && self.octaves == other.octaves
            && self.scales == other.scales
            && self.threshold == other.threshold
            && self.edge_ratio == other.edge_ratio
    }
}

/// Settings for blob detection and for the image-level feature family.
///
/// `pool`, `sigma`, `octaves`, `scales`, `threshold` and `edge_ratio` control
/// detection. `grid` and `pseudocount` only control how detections are
/// summarised, so changing them never changes which blobs are found.
#[derive(Debug, Clone, PartialEq)]
pub struct Params {
    /// Area-downsampling factor; `1.0` keeps native pixels. Fractions are allowed.
    pub pool: f64,
    /// Initial Gaussian blur in pooled pixels.
    pub sigma: f64,
    /// Number of scale doublings.
    pub octaves: usize,
    /// Gaussian intervals per octave.
    pub scales: usize,
    /// Minimum absolute DoG response, in units of the clipped image's
    /// root-mean-square deviation from its median (see `resample`).
    pub threshold: f64,
    /// Largest allowed principal-curvature ratio (SIFT's edge test).
    pub edge_ratio: f64,
    /// The image is split into `grid` x `grid` equal patches for the spatial features.
    pub grid: usize,
    /// Added to both counts in the dark/bright ratio.
    pub pseudocount: f64,
}

impl Default for Params {
    fn default() -> Self {
        Params {
            pool: 1.0,
            sigma: 1.6,
            octaves: 4,
            scales: 3,
            threshold: 0.05,
            edge_ratio: 10.0,
            grid: 4,
            pseudocount: 0.5,
        }
    }
}

impl Params {
    /// Number of scale bins: one per octave and interval pair.
    pub fn n_bins(&self) -> usize {
        self.octaves * self.scales
    }

    /// Reject settings that cannot produce a meaningful measurement.
    pub fn validate(&self) -> Result<()> {
        let finite = [
            self.pool,
            self.sigma,
            self.threshold,
            self.edge_ratio,
            self.pseudocount,
        ]
        .iter()
        .all(|value| value.is_finite());
        if !finite {
            return Err(Error::InvalidParameter(
                "detector parameters must be finite".into(),
            ));
        }
        if self.pool < 1.0 || self.sigma <= 0.0 || self.threshold <= 0.0 || self.edge_ratio <= 1.0 {
            return Err(Error::InvalidParameter(
                "need pool >= 1, sigma > 0, threshold > 0 and edge_ratio > 1".into(),
            ));
        }
        if self.octaves < 1 || self.scales < 1 {
            return Err(Error::InvalidParameter(
                "octaves and scales must be positive integers".into(),
            ));
        }
        // 2^octaves is used as an f64 stride and 11 * 2^(octaves-1) as a size.
        if self.octaves > 16 {
            return Err(Error::InvalidParameter("octaves must be at most 16".into()));
        }
        if self.grid < 1 {
            return Err(Error::InvalidParameter(
                "grid must be a positive integer".into(),
            ));
        }
        if self.pseudocount < 0.0 {
            return Err(Error::InvalidParameter(
                "pseudocount must be finite and nonnegative".into(),
            ));
        }
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn defaults_are_valid() {
        assert_eq!(Params::default().validate(), Ok(()));
        assert_eq!(Params::default().n_bins(), 12);
    }

    #[test]
    fn rejects_bad_values() {
        let bad = [
            Params {
                pool: 0.5,
                ..Params::default()
            },
            Params {
                sigma: 0.0,
                ..Params::default()
            },
            Params {
                threshold: -1.0,
                ..Params::default()
            },
            Params {
                edge_ratio: 1.0,
                ..Params::default()
            },
            Params {
                octaves: 0,
                ..Params::default()
            },
            Params {
                octaves: 17,
                ..Params::default()
            },
            Params {
                scales: 0,
                ..Params::default()
            },
            Params {
                grid: 0,
                ..Params::default()
            },
            Params {
                pseudocount: -0.1,
                ..Params::default()
            },
            Params {
                sigma: f64::NAN,
                ..Params::default()
            },
            Params {
                pool: f64::INFINITY,
                ..Params::default()
            },
        ];
        for params in bad {
            assert!(params.validate().is_err(), "{params:?} should be rejected");
        }
    }
}
