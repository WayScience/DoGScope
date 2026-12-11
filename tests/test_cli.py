"""
Tests for the cli module.
"""

import csv
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from tests.conftest import make_field


def run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-c", "from dogscope.cli import trigger; trigger()", *args],
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.fixture
def images(tmp_path: Path) -> list[Path]:
    paths = []
    for seed in range(3):
        path = tmp_path / f"field{seed}.npy"
        np.save(path, make_field(seed))
        paths.append(path)
    return paths


def test_measure_prints_json(images: list[Path]) -> None:
    result = run("measure", str(images[0]), "--name=DNA")
    assert result.returncode == 0, result.stderr
    columns = json.loads(result.stdout)
    assert columns["DoG_BrightBlobCount_DNA"] > 0


def test_flat_image_prints_null_not_nan(tmp_path: Path) -> None:
    path = tmp_path / "flat.npy"
    np.save(path, np.full((200, 200), 3.0, dtype=np.float32))
    result = run("measure", str(path))
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["DoG_DarkBrightRatio_Image"] is None


def test_reference_then_table(images: list[Path], tmp_path: Path) -> None:
    ref = tmp_path / "ref.json"
    fit = run("fit_reference", f"--images={tmp_path}/field*.npy", f"--output={ref}")
    assert fit.returncode == 0, fit.stderr
    assert "from 3 images" in fit.stdout

    out = tmp_path / "Image.csv"
    table = run(
        "table",
        f"--images={tmp_path}/field*.npy",
        f"--output={out}",
        "--name=DNA",
        f"--reference={ref}",
    )
    assert table.returncode == 0, table.stderr
    rows = list(csv.DictReader(out.open()))
    assert [r["ImageNumber"] for r in rows] == ["1", "2", "3"]
    assert rows[0]["FileName_DNA"] == "field0.npy"
    assert 0 <= float(rows[0]["DoG_BrightBlobJS_DNA"]) <= 1


def test_bad_settings_fail_cleanly(images: list[Path]) -> None:
    result = run("measure", str(images[0]), "--octaves=0")
    assert result.returncode != 0
    assert "at least 1" in result.stderr
