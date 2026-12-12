//! Error type shared by every fallible routine in the core crate.

use std::fmt;

/// Everything that can go wrong while measuring an image.
#[derive(Debug, Clone, PartialEq)]
pub enum Error {
    /// The pixel buffer length does not equal `width * height`.
    ShapeMismatch { expected: usize, actual: usize },
    /// The image has a zero-length dimension.
    EmptyImage,
    /// The image contains NaN or infinite values.
    NonFinite,
    /// A parameter is outside its documented range.
    InvalidParameter(String),
    /// The pooled image cannot support the requested number of octaves.
    ImageTooSmall { pooled_min: usize, required: usize },
    /// A reference spectrum does not fit the measurement settings.
    ReferenceMismatch(String),
}

impl fmt::Display for Error {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Error::ShapeMismatch { expected, actual } => write!(
                f,
                "pixel buffer has {actual} values but width * height is {expected}"
            ),
            Error::EmptyImage => write!(f, "image must have at least one row and one column"),
            Error::NonFinite => write!(f, "image contains NaN or infinite values"),
            Error::InvalidParameter(message) => write!(f, "{message}"),
            Error::ImageTooSmall {
                pooled_min,
                required,
            } => write!(
                f,
                "image too small for this pooling and octave count: the shortest pooled \
                 dimension is {pooled_min} pixels but at least {required} are required; \
                 reduce pool or octaves"
            ),
            Error::ReferenceMismatch(message) => write!(f, "{message}"),
        }
    }
}

impl std::error::Error for Error {}

/// Result alias used throughout the crate.
pub type Result<T> = std::result::Result<T, Error>;
