//! Signed difference-of-Gaussians blob detection (the detection stage of SIFT).
//!
//! This follows the scale-space extrema search of the Scale-Invariant Feature
//! Transform: D. G. Lowe, "Distinctive image features from scale-invariant
//! keypoints", International Journal of Computer Vision 60(2), 91-110, 2004,
//! doi:10.1023/B:VISI.0000029664.99615.94; and D. G. Lowe, "Object recognition
//! from local scale-invariant features", ICCV 1999,
//! doi:10.1109/ICCV.1999.790410.
//!
//! The detector omits sub-pixel refinement, orientation assignment and
//! descriptors, and it keeps the sign of each extremum.
//!
//! Sign convention: DoG is `coarser - finer`, so a locally bright blob center
//! gives a *negative* response and a locally dark center a *positive* one.

use crate::error::{Error, Result};
use crate::gaussian::gaussian_blur;
use crate::params::Params;
use crate::resample::{area_resample, normalize_robust, pooled_size};

/// Pixels excluded at every edge of each octave.
///
/// This is a small sampling margin, not the kernel support: the detections are
/// summed into density and scale-spectrum features, not matched against each
/// other, so a slightly truncated blur under the outermost pixels is
/// acceptable. Keeping the margin small also keeps the sampled area from
/// depending on the scale.
const BORDER: usize = 2;

/// One detected DoG extremum, in source-pixel units.
#[derive(Debug, Clone, PartialEq)]
pub struct Blob {
    pub x_px: f64,
    pub y_px: f64,
    /// Nominal Gaussian sigma of the detecting scale layer.
    pub sigma_px: f64,
    /// DoG value at the extremum; negative for a bright center.
    pub response: f32,
    /// `octave * scales + layer - 1`.
    pub scale_bin: usize,
}

impl Blob {
    /// `true` when the blob has a locally bright center.
    pub fn is_bright(&self) -> bool {
        self.response < 0.0
    }
}

/// Smallest pooled dimension that supports the strict-extremum and edge tests
/// with the sampling margin: `2 * BORDER` margins plus one sample.
pub fn required_pooled_size(octaves: usize) -> usize {
    (2 * BORDER + 1) << (octaves - 1)
}

/// Pooled image size for a source size and parameters.
pub fn pooled_shape(width: usize, height: usize, params: &Params) -> (usize, usize) {
    (
        pooled_size(width, params.pool),
        pooled_size(height, params.pool),
    )
}

/// Check the buffer and parameters shared by every entry point.
pub fn check_input(pixels: &[f32], width: usize, height: usize, params: &Params) -> Result<()> {
    params.validate()?;
    if width == 0 || height == 0 {
        return Err(Error::EmptyImage);
    }
    let expected = width
        .checked_mul(height)
        .ok_or_else(|| Error::InvalidParameter("image dimensions overflow".into()))?;
    if pixels.len() != expected {
        return Err(Error::ShapeMismatch {
            expected,
            actual: pixels.len(),
        });
    }
    if !pixels.iter().all(|value| value.is_finite()) {
        return Err(Error::NonFinite);
    }
    let (pooled_width, pooled_height) = pooled_shape(width, height, params);
    let required = required_pooled_size(params.octaves);
    let pooled_min = pooled_width.min(pooled_height);
    if pooled_min < required {
        return Err(Error::ImageTooSmall {
            pooled_min,
            required,
        });
    }
    Ok(())
}

/// A row-major single-channel plane.
struct Plane {
    width: usize,
    height: usize,
    data: Vec<f32>,
}

impl Plane {
    fn at(&self, x: usize, y: usize) -> f32 {
        self.data[y * self.width + x]
    }
}

/// `true` when `value` is a strict maximum or a strict minimum of its 26
/// neighbours in space and scale, whatever its sign. `current` is the layer
/// holding `(x, y)`; `others` are the layers just above and below.
fn is_strict_extremum(
    value: f32,
    x: usize,
    y: usize,
    current: &Plane,
    others: [&Plane; 2],
) -> bool {
    let mut is_max = true;
    let mut is_min = true;
    for dy in 0..3 {
        for dx in 0..3 {
            let (nx, ny) = (x + dx - 1, y + dy - 1);
            if !(dx == 1 && dy == 1) {
                let neighbour = current.at(nx, ny);
                is_max &= value > neighbour;
                is_min &= value < neighbour;
            }
            for other in others {
                let neighbour = other.at(nx, ny);
                is_max &= value > neighbour;
                is_min &= value < neighbour;
            }
        }
        if !(is_max || is_min) {
            return false;
        }
    }
    is_max || is_min
}

/// SIFT's Hessian test: keep compact blobs, reject elongated edge responses.
fn passes_edge_test(plane: &Plane, x: usize, y: usize, edge_limit: f32) -> bool {
    let value = plane.at(x, y);
    let dxx = plane.at(x + 1, y) + plane.at(x - 1, y) - 2.0 * value;
    let dyy = plane.at(x, y + 1) + plane.at(x, y - 1) - 2.0 * value;
    let dxy = (plane.at(x + 1, y + 1) - plane.at(x - 1, y + 1) - plane.at(x + 1, y - 1)
        + plane.at(x - 1, y - 1))
        / 4.0;
    let determinant = dxx * dyy - dxy * dxy;
    let trace = dxx + dyy;
    determinant > 0.0 && trace * trace < edge_limit * determinant
}

/// Detect signed DoG blobs in a row-major `width` x `height` image.
///
/// Intensities are clipped at the image's own 0.5th and 99.5th percentiles and
/// then standardised with the median and standard deviation of the clipped
/// values, so the result does not depend on the input's units, offset or gain.
pub fn detect_blobs(
    pixels: &[f32],
    width: usize,
    height: usize,
    params: &Params,
) -> Result<Vec<Blob>> {
    check_input(pixels, width, height, params)?;

    let normalized = normalize_robust(pixels);
    let (pooled_width, pooled_height) = pooled_shape(width, height, params);
    let pooled = area_resample(&normalized, width, height, pooled_width, pooled_height);

    // Pooled pixel spacing in source pixels; differs from `pool` after rounding.
    let spacing_x = width as f64 / pooled_width as f64;
    let spacing_y = height as f64 / pooled_height as f64;
    let spacing_mean = (spacing_x * spacing_y).sqrt();

    let scales = params.scales;
    let sigma = params.sigma;
    let threshold = params.threshold as f32;
    let edge_ratio = params.edge_ratio;
    let edge_limit = ((edge_ratio + 1.0) * (edge_ratio + 1.0) / edge_ratio) as f32;

    let mut blobs = Vec::new();
    let mut base = Plane {
        width: pooled_width,
        height: pooled_height,
        data: gaussian_blur(&pooled, pooled_width, pooled_height, sigma),
    };

    for octave in 0..params.octaves {
        let (plane_width, plane_height) = (base.width, base.height);
        let mut gaussians: Vec<Plane> = Vec::with_capacity(scales + 3);
        gaussians.push(base);
        for layer in 1..scales + 3 {
            let target = sigma * 2f64.powf(layer as f64 / scales as f64);
            let added = target * (1.0 - 2f64.powf(-2.0 / scales as f64)).sqrt();
            let blurred =
                gaussian_blur(&gaussians[layer - 1].data, plane_width, plane_height, added);
            gaussians.push(Plane {
                width: plane_width,
                height: plane_height,
                data: blurred,
            });
        }

        // Coarser minus finer: negative = bright center, positive = dark center.
        let dogs: Vec<Plane> = gaussians
            .windows(2)
            .map(|pair| Plane {
                width: plane_width,
                height: plane_height,
                data: pair[1]
                    .data
                    .iter()
                    .zip(&pair[0].data)
                    .map(|(coarse, fine)| coarse - fine)
                    .collect(),
            })
            .collect();

        let stride = 2f64.powi(octave as i32);
        if plane_width > 2 * BORDER && plane_height > 2 * BORDER {
            for layer in 1..=scales {
                let current = &dogs[layer];
                let neighbours = [&dogs[layer - 1], &dogs[layer + 1]];
                let nominal = sigma * 2f64.powf(octave as f64 + layer as f64 / scales as f64);
                for y in BORDER..plane_height - BORDER {
                    for x in BORDER..plane_width - BORDER {
                        let value = current.at(x, y);
                        if value.abs() >= threshold
                            && is_strict_extremum(value, x, y, current, neighbours)
                            && passes_edge_test(current, x, y, edge_limit)
                        {
                            blobs.push(Blob {
                                x_px: (x as f64 * stride + 0.5) * spacing_x,
                                y_px: (y as f64 * stride + 0.5) * spacing_y,
                                sigma_px: nominal * spacing_mean,
                                response: value,
                                scale_bin: octave * scales + layer - 1,
                            });
                        }
                    }
                }
            }
        }

        // The next octave starts from the blur level that is one doubling up.
        let source = &gaussians[scales];
        let next_width = source.width.div_ceil(2);
        let next_height = source.height.div_ceil(2);
        let mut data = Vec::with_capacity(next_width * next_height);
        for y in (0..source.height).step_by(2) {
            for x in (0..source.width).step_by(2) {
                data.push(source.at(x, y));
            }
        }
        base = Plane {
            width: next_width,
            height: next_height,
            data,
        };
    }
    Ok(blobs)
}

#[cfg(test)]
mod tests {
    use super::*;

    /// A smooth Gaussian bump of the given sign on a flat background.
    fn bump_image(size: usize, sigma: f64, bright: bool) -> Vec<f32> {
        let center = size as f64 / 2.0;
        let mut data = vec![0.0f32; size * size];
        for y in 0..size {
            for x in 0..size {
                let r2 = (x as f64 - center).powi(2) + (y as f64 - center).powi(2);
                let bump = (-r2 / (2.0 * sigma * sigma)).exp() as f32;
                data[y * size + x] = if bright { bump } else { 1.0 - bump };
            }
        }
        data
    }

    #[test]
    fn bright_bump_is_a_negative_response_at_its_center() {
        let image = bump_image(256, 8.0, true);
        let blobs = detect_blobs(&image, 256, 256, &Params::default()).unwrap();
        assert!(!blobs.is_empty());
        let strongest = blobs
            .iter()
            .max_by(|a, b| a.response.abs().total_cmp(&b.response.abs()))
            .unwrap();
        assert!(strongest.is_bright());
        assert!((strongest.x_px - 128.0).abs() < 4.0, "{strongest:?}");
        assert!((strongest.y_px - 128.0).abs() < 4.0, "{strongest:?}");
        // A sigma-8 bump should be caught near a nominal sigma of about 8.
        assert!((4.0..=16.0).contains(&strongest.sigma_px), "{strongest:?}");
    }

    #[test]
    fn dark_bump_is_a_positive_response() {
        let image = bump_image(256, 8.0, false);
        let blobs = detect_blobs(&image, 256, 256, &Params::default()).unwrap();
        let strongest = blobs
            .iter()
            .max_by(|a, b| a.response.abs().total_cmp(&b.response.abs()))
            .unwrap();
        assert!(!strongest.is_bright());
    }

    #[test]
    fn inverting_the_image_swaps_signs() {
        let image = bump_image(192, 6.0, true);
        let inverted: Vec<f32> = image.iter().map(|v| 1.0 - v).collect();
        let a = detect_blobs(&image, 192, 192, &Params::default()).unwrap();
        let b = detect_blobs(&inverted, 192, 192, &Params::default()).unwrap();
        assert_eq!(a.len(), b.len());
        assert!(a.iter().zip(&b).all(|(p, q)| p.is_bright() != q.is_bright()
            && p.scale_bin == q.scale_bin
            && (p.x_px - q.x_px).abs() < 1e-9));
    }

    #[test]
    fn flat_image_has_no_blobs() {
        let image = vec![0.7f32; 200 * 200];
        assert!(detect_blobs(&image, 200, 200, &Params::default())
            .unwrap()
            .is_empty());
    }

    #[test]
    fn rejects_bad_input() {
        let params = Params::default();
        assert_eq!(
            detect_blobs(&[0.0; 10], 4, 4, &params),
            Err(Error::ShapeMismatch {
                expected: 16,
                actual: 10
            })
        );
        assert_eq!(detect_blobs(&[], 0, 4, &params), Err(Error::EmptyImage));
        let mut image = vec![0.0f32; 200 * 200];
        image[7] = f32::NAN;
        assert_eq!(
            detect_blobs(&image, 200, 200, &params),
            Err(Error::NonFinite)
        );
        let small = vec![0.0f32; 30 * 30];
        assert!(matches!(
            detect_blobs(&small, 30, 30, &params),
            Err(Error::ImageTooSmall {
                pooled_min: 30,
                required: 40
            })
        ));
        // pooling shrinks the usable size further
        let pooled = Params {
            pool: 2.0,
            ..Params::default()
        };
        let medium = vec![0.0f32; 40 * 40];
        assert!(matches!(
            detect_blobs(&medium, 40, 40, &pooled),
            Err(Error::ImageTooSmall {
                pooled_min: 20,
                required: 40
            })
        ));
    }

    #[test]
    fn required_size_matches_octaves() {
        assert_eq!(required_pooled_size(1), 5);
        assert_eq!(required_pooled_size(4), 40);
    }
}
