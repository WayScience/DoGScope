"""
Regenerate the fixtures that tie the WebAssembly build to the Python package.

    uv run python tools/make_wasm_fixture.py

Writes ``tests/fixtures/wasm_field.f32`` (raw little-endian float32 pixels) and
``tests/fixtures/wasm_expected.json`` (what the native Python build returns for
the same pixels). ``tests/wasm/wasm_parity.test.mjs`` replays them through the
compiled ``.wasm`` module and demands the same answers.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import dogscope as d  # noqa: E402
from tests.conftest import make_field  # noqa: E402

SHAPE = (200, 240)
CASES: dict[str, dict[str, Any]] = {
    "default": {},
    "native_pixels": {"pool": 1.0, "sigma": 2.0, "octaves": 3, "grid": 3},
    "fractional_pool": {"pool": 1.5, "scales": 4, "threshold": 0.002},
}


def jsonable(value: float) -> float | None:
    return None if value != value else value  # noqa: PLR0124 - NaN check


def main() -> None:
    image = make_field(5, shape=SHAPE)
    out = ROOT / "tests/fixtures"
    out.mkdir(parents=True, exist_ok=True)
    image.astype("<f4").tofile(out / "wasm_field.f32")

    expected: dict = {"width": SHAPE[1], "height": SHAPE[0], "cases": {}}
    for label, kwargs in CASES.items():
        settings = d.Settings(**kwargs)
        columns = d.measure_image(image, "DNA", settings, scale_columns=True)
        blobs = d.detect_blobs(image, settings)
        flat = np.column_stack(
            [blobs.x_px, blobs.y_px, blobs.sigma_px, blobs.response, blobs.scale_bin]
        ).ravel()
        expected["cases"][label] = {
            "options": kwargs,
            "columns": [[k, jsonable(v)] for k, v in columns.items()],
            "blobs": flat.tolist(),
        }

    reference = d.fit_reference([make_field(s, shape=SHAPE) for s in (1, 2, 3)])
    with_reference = d.measure_image(image, "DNA", reference=reference)
    expected["reference"] = {
        "bright": list(reference.bright),
        "dark": list(reference.dark),
        "columns": [[k, jsonable(v)] for k, v in with_reference.items()],
    }
    expected["default_params"] = d.Settings().resolved()
    (out / "wasm_expected.json").write_text(json.dumps(expected) + "\n")
    sys.stdout.write(f"wrote {len(CASES) + 1} cases to {out}\n")


if __name__ == "__main__":
    main()
