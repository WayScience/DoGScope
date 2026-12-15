//! Reference scale spectra and the Jensen-Shannon distance to them.

use crate::error::{Error, Result};
use crate::features::Measurement;
use crate::params::Params;

/// The typical blob scale distribution of a set of images, for one channel.
///
/// Each image contributes equally: its per-sign scale counts are normalised to
/// probabilities and the probabilities are averaged. Images with no blobs of a
/// sign do not contribute to that sign.
#[derive(Debug, Clone, PartialEq)]
pub struct Reference {
    /// Mean scale probabilities for bright-center blobs (empty sum if no image had any).
    pub bright: Vec<f64>,
    /// Mean scale probabilities for dark-center blobs.
    pub dark: Vec<f64>,
    /// Number of images that contributed to `bright`.
    pub bright_images: usize,
    /// Number of images that contributed to `dark`.
    pub dark_images: usize,
    /// Settings the source images were measured with, when known. A reference
    /// built from raw counts carries none, and the compatibility check is
    /// skipped for it.
    pub settings: Option<Params>,
}

fn mean_spectrum(spectra: &[Vec<f64>], n_bins: usize) -> Vec<f64> {
    let mut mean = vec![0.0; n_bins];
    if spectra.is_empty() {
        return mean;
    }
    for spectrum in spectra {
        for (slot, value) in mean.iter_mut().zip(spectrum) {
            *slot += value;
        }
    }
    for slot in &mut mean {
        *slot /= spectra.len() as f64;
    }
    mean
}

fn normalised(counts: &[u32]) -> Option<Vec<f64>> {
    let total: u64 = counts.iter().map(|c| u64::from(*c)).sum();
    (total > 0).then(|| {
        counts
            .iter()
            .map(|c| f64::from(*c) / total as f64)
            .collect()
    })
}

impl Reference {
    /// Build a reference from measurements taken with identical detection settings.
    pub fn from_measurements(measurements: &[Measurement]) -> Result<Reference> {
        if let Some(first) = measurements.first() {
            if measurements
                .iter()
                .any(|m| !m.params.detection_settings_match(&first.params))
            {
                return Err(Error::ReferenceMismatch(
                    "reference images use different detection settings".into(),
                ));
            }
        }
        let pairs: Vec<(&[u32], &[u32])> = measurements
            .iter()
            .map(|m| (m.bright_counts.as_slice(), m.dark_counts.as_slice()))
            .collect();
        Reference::from_counts(&pairs).map(|reference| Reference {
            settings: measurements.first().map(|m| m.params.clone()),
            ..reference
        })
    }

    /// Build a reference from per-image `(bright, dark)` scale counts.
    pub fn from_counts(images: &[(&[u32], &[u32])]) -> Result<Reference> {
        let Some((first, _)) = images.first() else {
            return Err(Error::ReferenceMismatch(
                "a reference needs at least one image".into(),
            ));
        };
        let n_bins = first.len();
        if images
            .iter()
            .any(|(bright, dark)| bright.len() != n_bins || dark.len() != n_bins)
        {
            return Err(Error::ReferenceMismatch(
                "reference images use different scale bins".into(),
            ));
        }
        let bright: Vec<Vec<f64>> = images.iter().filter_map(|(b, _)| normalised(b)).collect();
        let dark: Vec<Vec<f64>> = images.iter().filter_map(|(_, d)| normalised(d)).collect();
        Ok(Reference {
            bright: mean_spectrum(&bright, n_bins),
            dark: mean_spectrum(&dark, n_bins),
            bright_images: bright.len(),
            dark_images: dark.len(),
            settings: None,
        })
    }

    /// Number of scale bins.
    pub fn n_bins(&self) -> usize {
        self.bright.len()
    }
}

/// Base-2 Jensen-Shannon *distance* (square root of the divergence) between a
/// histogram of counts and a probability vector. It is 0 for identical
/// distributions and 1 for disjoint ones. Returns NaN when either side is empty.
pub fn js_distance(counts: &[u32], probabilities: &[f64]) -> f64 {
    let count_total: f64 = counts.iter().map(|c| f64::from(*c)).sum();
    let probability_total: f64 = probabilities.iter().sum();
    if count_total <= 0.0 || probability_total <= 0.0 {
        return f64::NAN;
    }
    let mut divergence = 0.0;
    for (count, probability) in counts.iter().zip(probabilities) {
        let p = f64::from(*count) / count_total;
        let q = probability / probability_total;
        let m = 0.5 * (p + q);
        if p > 0.0 {
            divergence += 0.5 * p * (p / m).ln();
        }
        if q > 0.0 {
            divergence += 0.5 * q * (q / m).ln();
        }
    }
    // Guard against tiny negative values from rounding.
    (divergence.max(0.0) / std::f64::consts::LN_2)
        .sqrt()
        .min(1.0)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn identical_distributions_are_at_distance_zero() {
        let d = js_distance(&[2, 4, 6], &[1.0 / 6.0, 2.0 / 6.0, 3.0 / 6.0]);
        assert!(d.abs() < 1e-7, "{d}");
    }

    #[test]
    fn disjoint_distributions_are_at_distance_one() {
        let d = js_distance(&[5, 0, 0], &[0.0, 0.5, 0.5]);
        assert!((d - 1.0).abs() < 1e-12, "{d}");
    }

    #[test]
    fn matches_a_hand_computed_value() {
        // p = (0.5, 0.5), q = (1, 0): m = (0.75, 0.25)
        // JSD = 0.5*KL(p||m) + 0.5*KL(q||m); distance = sqrt(JSD / ln 2)
        let kl_p = 0.5 * (0.5f64 / 0.75).ln() + 0.5 * (0.5f64 / 0.25).ln();
        let kl_q = (1.0f64 / 0.75).ln();
        let expected = ((0.5 * kl_p + 0.5 * kl_q) / std::f64::consts::LN_2).sqrt();
        let d = js_distance(&[1, 1], &[1.0, 0.0]);
        assert!((d - expected).abs() < 1e-12, "{d} vs {expected}");
    }

    #[test]
    fn empty_sides_are_missing() {
        assert!(js_distance(&[0, 0], &[0.5, 0.5]).is_nan());
        assert!(js_distance(&[1, 0], &[0.0, 0.0]).is_nan());
    }

    #[test]
    fn counts_are_scale_free() {
        let a = js_distance(&[1, 2, 3], &[0.2, 0.3, 0.5]);
        let b = js_distance(&[100, 200, 300], &[0.2, 0.3, 0.5]);
        assert!((a - b).abs() < 1e-12);
    }
}
