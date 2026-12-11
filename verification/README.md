# Verification inventory

These checks cover small properties, not the correctness of the whole package.
A check that passes on a copy of an algorithm does not verify the production code, so every row names the production target.

| Target                                                              | Property                                                                                                                              | Tool                              | Assumptions/bounds                                                              | Status                                                                                       |
| ------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------- | ------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------- |
| Rust `reflect_index` (harness in `crates/dogscope_core/src/lib.rs`) | Result is a valid index; identity inside the line; mirrors about both ends; period `2 * len`                                          | Kani 0.68.0                       | `1 <= len <= 64`, `-4096 <= index <= 4096`                                      | Proof established locally (2026-12-11, 16 of 16 checks, 1 of 1 harnesses); not yet run in CI |
| Python `measure_image`                                              | Counts are non-negative integers; scale-bin counts sum to totals; fractions in `[0, 1]`; ratio is NaN exactly when there are no blobs | Hypothesis 6.170.15               | Generated 180-300 px images (noise, blobs, constant, ramp), 40 examples per run | Checked by `pytest`                                                                          |
| Python `measure_image`                                              | An exact power-of-two intensity gain changes nothing                                                                                  | Hypothesis                        | Same images, gains `2**-10` to `2**10`                                          | Checked by `pytest`                                                                          |
| Python `Settings`                                                   | Any combination of settings, including NaN, infinities and negatives, either runs or raises `ValueError` (never a Rust panic)         | Hypothesis                        | Fixed 150 x 170 image                                                           | Checked by `pytest`                                                                          |
| Native `js_distance`                                                | Result is in `[0, 1]` (NaN for an empty side), is scale-free in the probabilities, and is 0 against itself                            | Hypothesis                        | Up to 40 bins                                                                   | Checked by `pytest`                                                                          |
| Rust core vs independent SciPy/scikit-image code                    | Same blobs (count, position, scale bin, response) on 15 settings x seed cases                                                         | `tests/test_parity.py`            | Float32 responses compared to 2e-6 absolute                                     | Checked by `pytest`                                                                          |
| WebAssembly build vs Python                                         | Same columns and blobs on the same pixels, same JS columns, same error cases                                                          | `tests/wasm/wasm_parity.test.mjs` | Relative 1e-9                                                                   | Checked by `node --test`                                                                     |

The Hypothesis rows are generated concrete examples, not proofs.
There are no CrossHair contracts: the package has no pure Python helper worth a contract, so the template's instructional example was removed rather than kept as a green check that verifies nothing here.

After a check runs, record its date, tool version, source revision, result, assumptions, and bounds.
Use honest statuses: `Checked in CI`, `Failed`, `Not checked`, or `Proof established`.

## Rust checks

The core crate contains a Kani harness next to the production function that the blur uses to reflect indices at image borders.
It does not verify a separate implementation. Read its input assumptions before interpreting a result.
The bounded domain is a starting point, not a claim about arbitrary image sizes.

```sh
cargo install --locked kani-verifier --version 0.68.0
cargo kani setup
cargo kani -p dogscope_core
```

After setup, `uv run --frozen poe verify-rust` runs the same harness.
The separate Linux Kani job (`.github/workflows/formal-verification.yml`) does not change `cargo test` or require Kani for normal development.

Kani checks assertions and safety properties under the stated assumptions and bounds.
An insufficient unwind bound, excluded real input, unsupported operation, or failed check is not a successful verification.

## Maintenance

1. Inspect the production function and existing tests before adding a property.
1. Select a precise input/output invariant that matters for the research result.
1. Keep assumptions consistent with real callers and document excluded inputs.
1. Run the focused check and the normal tests after each change.
1. Record the result and remaining gaps in this inventory.

See `.agents/skills/formal-verification/SKILL.md` for the review process.
