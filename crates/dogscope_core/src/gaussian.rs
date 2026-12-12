//! Separable Gaussian blur with reflect boundaries.
//!
//! The arithmetic is arranged to match `scipy.ndimage.gaussian_filter` on
//! float32 images (truncate 4, mode `reflect`): float64 kernel and
//! accumulation, float32 storage between the two axis passes.

/// Index of the sample that stands in for position `index` when a line of
/// `len` samples is extended past its ends by half-sample reflection
/// (`d c b a | a b c d | d c b a`).
///
/// Works for any distance past the ends, including distances larger than the
/// line itself, by folding with period `2 * len`.
pub fn reflect_index(index: isize, len: usize) -> usize {
    debug_assert!(len > 0);
    let period = 2 * len as isize;
    let folded = index.rem_euclid(period);
    if folded >= len as isize {
        (period - 1 - folded) as usize
    } else {
        folded as usize
    }
}

/// NumPy's pairwise summation for a contiguous `f64` slice, so that kernel
/// normalisation rounds exactly as `numpy.sum` does.
fn pairwise_sum(values: &[f64]) -> f64 {
    const BLOCK: usize = 128;
    let n = values.len();
    if n < 8 {
        let mut total = 0.0;
        for value in values {
            total += value;
        }
        total
    } else if n <= BLOCK {
        let mut r = [0.0f64; 8];
        r.copy_from_slice(&values[..8]);
        let mut i = 8;
        while i < n - (n % 8) {
            for (lane, slot) in r.iter_mut().enumerate() {
                *slot += values[i + lane];
            }
            i += 8;
        }
        let mut total = ((r[0] + r[1]) + (r[2] + r[3])) + ((r[4] + r[5]) + (r[6] + r[7]));
        while i < n {
            total += values[i];
            i += 1;
        }
        total
    } else {
        let mut half = n / 2;
        half -= half % 8;
        pairwise_sum(&values[..half]) + pairwise_sum(&values[half..])
    }
}

/// Normalised Gaussian weights for offsets `-radius..=radius`, where
/// `radius = int(4 * sigma + 0.5)`. Returns the half kernel `w[0..=radius]`
/// with `w[0]` the centre weight (the kernel is symmetric).
pub fn half_kernel(sigma: f64) -> Vec<f64> {
    let radius = (4.0 * sigma + 0.5) as usize;
    let scale = -0.5 / (sigma * sigma);
    let mut full = Vec::with_capacity(2 * radius + 1);
    for offset in -(radius as isize)..=(radius as isize) {
        let x = offset as f64;
        full.push((scale * x * x).exp());
    }
    let total = pairwise_sum(&full);
    full.iter()
        .skip(radius)
        .map(|value| value / total)
        .collect()
}

/// Blur along rows (axis 0, i.e. between lines of constant `x`).
fn blur_vertical(src: &[f32], width: usize, height: usize, kernel: &[f64]) -> Vec<f32> {
    let mut out = vec![0.0f32; src.len()];
    let mut acc = vec![0.0f64; width];
    for y in 0..height {
        let centre = &src[y * width..(y + 1) * width];
        for (slot, value) in acc.iter_mut().zip(centre) {
            *slot = f64::from(*value) * kernel[0];
        }
        for (offset, weight) in kernel.iter().enumerate().skip(1) {
            let above = reflect_index(y as isize - offset as isize, height);
            let below = reflect_index((y + offset) as isize, height);
            let up = &src[above * width..(above + 1) * width];
            let down = &src[below * width..(below + 1) * width];
            for ((slot, a), b) in acc.iter_mut().zip(up).zip(down) {
                *slot += (f64::from(*a) + f64::from(*b)) * weight;
            }
        }
        for (slot, value) in out[y * width..(y + 1) * width].iter_mut().zip(&acc) {
            *slot = *value as f32;
        }
    }
    out
}

/// Blur along columns (axis 1).
fn blur_horizontal(src: &[f32], width: usize, height: usize, kernel: &[f64]) -> Vec<f32> {
    let radius = kernel.len() - 1;
    let mut out = vec![0.0f32; src.len()];
    // Extend each line once so the inner loop needs no index folding.
    let mut line = vec![0.0f64; width + 2 * radius];
    for y in 0..height {
        let row = &src[y * width..(y + 1) * width];
        for (slot, position) in line.iter_mut().zip(-(radius as isize)..) {
            *slot = f64::from(row[reflect_index(position, width)]);
        }
        for x in 0..width {
            let centre = x + radius;
            let mut total = line[centre] * kernel[0];
            for (offset, weight) in kernel.iter().enumerate().skip(1) {
                total += (line[centre - offset] + line[centre + offset]) * weight;
            }
            out[y * width + x] = total as f32;
        }
    }
    out
}

/// Gaussian blur of a row-major `width` x `height` image.
pub fn gaussian_blur(src: &[f32], width: usize, height: usize, sigma: f64) -> Vec<f32> {
    let kernel = half_kernel(sigma);
    let vertical = blur_vertical(src, width, height, &kernel);
    blur_horizontal(&vertical, width, height, &kernel)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn reflect_matches_half_sample_symmetry() {
        let len = 4;
        let expected = [1, 0, 0, 1, 2, 3, 3, 2, 1, 0, 0, 1];
        for (offset, want) in expected.iter().enumerate() {
            assert_eq!(reflect_index(offset as isize - 2, len), *want);
        }
        assert_eq!(reflect_index(-9, 3), 2);
        assert_eq!(reflect_index(100, 1), 0);
    }

    #[test]
    fn kernel_sums_to_one() {
        for sigma in [0.5, 1.6, 3.2, 5.1, 20.0] {
            let half = half_kernel(sigma);
            let total: f64 = half[0] + 2.0 * half[1..].iter().sum::<f64>();
            assert!((total - 1.0).abs() < 1e-12, "sigma {sigma}: {total}");
            assert!(half.windows(2).all(|pair| pair[0] >= pair[1]));
        }
    }

    #[test]
    fn pairwise_sum_matches_naive_within_rounding() {
        let values: Vec<f64> = (0..300)
            .map(|i| (f64::from(i) * 0.37).sin().abs())
            .collect();
        for n in [1, 5, 8, 29, 128, 129, 300] {
            let naive: f64 = values[..n].iter().sum();
            assert!((pairwise_sum(&values[..n]) - naive).abs() < 1e-12);
        }
    }

    #[test]
    fn constant_image_is_unchanged() {
        let src = vec![0.25f32; 9 * 7];
        let out = gaussian_blur(&src, 9, 7, 3.0);
        assert!(out.iter().all(|value| (value - 0.25).abs() < 1e-6));
    }

    #[test]
    fn impulse_is_symmetric_and_mass_preserving() {
        let (width, height) = (31, 25);
        let mut src = vec![0.0f32; width * height];
        src[12 * width + 15] = 1.0;
        let out = gaussian_blur(&src, width, height, 2.0);
        let total: f32 = out.iter().sum();
        assert!((total - 1.0).abs() < 1e-4);
        assert!((out[12 * width + 13] - out[12 * width + 17]).abs() < 1e-7);
        assert!((out[10 * width + 15] - out[14 * width + 15]).abs() < 1e-7);
        assert!(out[12 * width + 15] > out[12 * width + 14]);
    }
}
