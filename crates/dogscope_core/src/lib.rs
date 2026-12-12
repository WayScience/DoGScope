//! Core routines for dogscope: signed difference-of-Gaussians blob features for
//! image quality control.
//!
//! This crate is plain Rust with no dependencies, so it can be unit tested with
//! `cargo test`, linked from other Rust code, and compiled to WebAssembly. The
//! sibling `dogscope_python` and `dogscope_wasm` crates wrap it.
//!
//! The usual entry point is [`measure`], which detects blobs and returns a
//! [`Measurement`] whose [`Measurement::columns`] are feature names and
//! values, ready to use as table columns.

mod detect;
mod error;
mod features;
mod gaussian;
mod params;
mod reference;
mod resample;

pub use detect::{check_input, detect_blobs, pooled_shape, required_pooled_size, Blob};
pub use error::{Error, Result};
pub use features::{measure, Measurement, CATEGORY, DENSITY_AREA_PX};
pub use gaussian::{gaussian_blur, reflect_index};
pub use params::Params;
pub use reference::{js_distance, Reference};
pub use resample::{area_resample, normalize_percentile, percentile_in_place, pooled_size};

#[cfg(kani)]
mod verification {
    use super::reflect_index;

    #[kani::proof]
    fn reflect_index_stays_in_bounds_and_is_symmetric() {
        let len: usize = kani::any();
        kani::assume(len >= 1 && len <= 64);
        let index: isize = kani::any();
        kani::assume(index >= -4096 && index <= 4096);

        let folded = reflect_index(index, len);
        // always a valid sample
        assert!(folded < len);
        // identity inside the line
        if index >= 0 && (index as usize) < len {
            assert_eq!(folded, index as usize);
        }
        // half-sample symmetry about the ends: -1 - i mirrors i
        assert_eq!(reflect_index(-1 - index, len), folded);
        // periodic with period 2 * len
        assert_eq!(reflect_index(index + 2 * len as isize, len), folded);
    }
}
