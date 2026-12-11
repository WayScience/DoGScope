//! Area-weighted downsampling and intensity normalisation.

/// One output sample's contributing input range and weights.
struct Span {
    start: usize,
    weights: Vec<f64>,
}

/// Overlap weights that average `old` input samples into `new` output samples,
/// each output sample covering an equal slice of the input (the 1D form of
/// scikit-image's `resize_local_mean(grid_mode=True)`).
fn spans(old: usize, new: usize) -> Vec<Span> {
    let step = old as f64 / new as f64;
    (0..new)
        .map(|i| {
            let lower = i as f64 * step;
            let upper = if i + 1 == new {
                old as f64
            } else {
                (i + 1) as f64 * step
            };
            let first = lower.floor() as usize;
            let last = ((upper.ceil() as usize).max(first + 1)).min(old);
            let mut weights: Vec<f64> = (first..last)
                .map(|j| (upper.min((j + 1) as f64) - lower.max(j as f64)).max(0.0))
                .collect();
            let total: f64 = weights.iter().sum();
            for weight in &mut weights {
                *weight /= total;
            }
            Span {
                start: first,
                weights,
            }
        })
        .collect()
}

/// Number of samples after pooling `size` samples by `pool`
/// (`floor(size / pool + 0.5)`, at least 1).
pub fn pooled_size(size: usize, pool: f64) -> usize {
    ((size as f64 / pool + 0.5).floor() as usize).max(1)
}

/// Area-average a `width` x `height` image down to `new_width` x `new_height`.
pub fn area_resample(
    src: &[f32],
    width: usize,
    height: usize,
    new_width: usize,
    new_height: usize,
) -> Vec<f32> {
    if (width, height) == (new_width, new_height) {
        return src.to_vec();
    }
    // Horizontal pass into f64, then vertical pass, rounding to f32 once.
    let columns = spans(width, new_width);
    let mut across = vec![0.0f64; new_width * height];
    for y in 0..height {
        let row = &src[y * width..(y + 1) * width];
        for (x, span) in columns.iter().enumerate() {
            across[y * new_width + x] = span
                .weights
                .iter()
                .zip(&row[span.start..])
                .map(|(weight, value)| weight * f64::from(*value))
                .sum();
        }
    }
    let rows = spans(height, new_height);
    let mut out = vec![0.0f32; new_width * new_height];
    for (y, span) in rows.iter().enumerate() {
        for x in 0..new_width {
            let total: f64 = span
                .weights
                .iter()
                .enumerate()
                .map(|(k, weight)| weight * across[(span.start + k) * new_width + x])
                .sum();
            out[y * new_width + x] = total as f32;
        }
    }
    out
}

/// `q`-th percentile (0..=100) of `data` by linear interpolation between order
/// statistics, matching `numpy.percentile`'s default. Reorders `data`.
pub fn percentile_in_place(data: &mut [f32], q: f64) -> f64 {
    let n = data.len();
    let virtual_index = q / 100.0 * (n - 1) as f64;
    let below = virtual_index.floor() as usize;
    let gamma = virtual_index - below as f64;
    let (_, &mut lower, upper_part) = data.select_nth_unstable_by(below, f32::total_cmp);
    let lower = f64::from(lower);
    let upper = upper_part
        .iter()
        .copied()
        .min_by(f32::total_cmp)
        .map_or(lower, f64::from);
    // numpy's `_lerp`, which is symmetric in the two endpoints.
    let diff = upper - lower;
    if gamma >= 0.5 {
        upper - diff * (1.0 - gamma)
    } else {
        lower + diff * gamma
    }
}

/// Robustly rescale to `[0, 1]` using the 0.5th and 99.5th percentiles.
/// A constant image maps to zeros.
pub fn normalize_percentile(src: &[f32]) -> Vec<f32> {
    let mut scratch = src.to_vec();
    let low = percentile_in_place(&mut scratch, 0.5);
    let high = percentile_in_place(&mut scratch, 99.5);
    if high > low {
        let range = high - low;
        src.iter()
            .map(|value| ((f64::from(*value) - low) / range).clamp(0.0, 1.0) as f32)
            .collect()
    } else {
        vec![0.0; src.len()]
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn pooled_size_rounds_half_up() {
        assert_eq!(pooled_size(520, 2.0), 260);
        assert_eq!(pooled_size(5, 2.0), 3);
        assert_eq!(pooled_size(100, 1.5), 67);
        assert_eq!(pooled_size(1, 4.0), 1);
    }

    #[test]
    fn integer_pooling_is_a_box_mean() {
        let src: Vec<f32> = (0..16).map(|v| v as f32).collect();
        let out = area_resample(&src, 4, 4, 2, 2);
        assert_eq!(out, vec![2.5, 4.5, 10.5, 12.5]);
    }

    #[test]
    fn fractional_pooling_preserves_the_mean() {
        let (width, height) = (37, 29);
        let src: Vec<f32> = (0..width * height)
            .map(|v| ((v * 7919) % 101) as f32)
            .collect();
        let (new_width, new_height) = (pooled_size(width, 1.5), pooled_size(height, 1.5));
        let out = area_resample(&src, width, height, new_width, new_height);
        let mean_in = src.iter().map(|v| f64::from(*v)).sum::<f64>() / src.len() as f64;
        let mean_out = out.iter().map(|v| f64::from(*v)).sum::<f64>() / out.len() as f64;
        assert!((mean_in - mean_out).abs() < 0.5, "{mean_in} vs {mean_out}");
        assert!(out.iter().all(|v| (0.0..=100.0).contains(v)));
    }

    #[test]
    fn upsampling_weights_still_sum_to_one() {
        for span in spans(3, 7) {
            assert!((span.weights.iter().sum::<f64>() - 1.0).abs() < 1e-12);
        }
    }

    #[test]
    fn percentile_matches_linear_interpolation() {
        let mut data: Vec<f32> = vec![10.0, 0.0, 30.0, 20.0, 40.0];
        assert_eq!(percentile_in_place(&mut data, 50.0), 20.0);
        assert_eq!(percentile_in_place(&mut data, 0.0), 0.0);
        assert_eq!(percentile_in_place(&mut data, 100.0), 40.0);
        assert!((percentile_in_place(&mut data, 12.5) - 5.0).abs() < 1e-12);
        let mut single = vec![7.0f32];
        assert_eq!(percentile_in_place(&mut single, 99.5), 7.0);
    }

    #[test]
    fn normalisation_is_affine_invariant() {
        let src: Vec<f32> = (0..500).map(|v| ((v * 31) % 97) as f32).collect();
        let shifted: Vec<f32> = src.iter().map(|v| v * 4.0 + 100.0).collect();
        let a = normalize_percentile(&src);
        let b = normalize_percentile(&shifted);
        for (x, y) in a.iter().zip(&b) {
            assert!((x - y).abs() < 1e-6);
        }
        assert!(a.iter().all(|v| (0.0..=1.0).contains(v)));
        assert!(normalize_percentile(&[3.0; 10]).iter().all(|v| *v == 0.0));
    }
}
