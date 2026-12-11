"""
In-process tests for the cli module, so coverage sees the code that runs.
"""

import csv
import json
from pathlib import Path

import numpy as np
import pytest

from dogscope import cli
from tests.conftest import make_field


@pytest.fixture
def folder(tmp_path: Path) -> Path:
    for seed in range(3):
        np.save(tmp_path / f"f{seed}.npy", make_field(seed))
    return tmp_path


def test_measure(folder: Path, capsys: pytest.CaptureFixture[str]) -> None:
    cli.DoGScopeCLI().measure(str(folder / "f0.npy"), name="DNA", scale_columns=True)
    columns = json.loads(capsys.readouterr().out)
    assert "DoG_DarkBlobScaleCount_DNA_12" in columns


def test_measure_with_reference(
    folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    ref = folder / "ref.json"
    cli.DoGScopeCLI().fit_reference(f"{folder}/f*.npy", str(ref), octaves=4)
    assert "3 images" in capsys.readouterr().out
    cli.DoGScopeCLI().measure(str(folder / "f0.npy"), reference=str(ref))
    assert "DoG_BrightBlobJS_Image" in json.loads(capsys.readouterr().out)


def test_table_with_comma_list(
    folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = folder / "t.csv"
    images = f"{folder / 'f0.npy'},{folder / 'f1.npy'}"
    cli.DoGScopeCLI().table(images, str(out), name="Actin", grid=2)
    assert "2 rows" in capsys.readouterr().out
    rows = list(csv.DictReader(out.open()))
    assert [r["FileName_Actin"] for r in rows] == ["f0.npy", "f1.npy"]


def test_table_names_the_failing_file(folder: Path) -> None:
    np.save(folder / "tiny.npy", np.zeros((20, 20), dtype=np.float32))
    with pytest.raises(SystemExit, match=r"tiny\.npy: image too small"):
        cli.DoGScopeCLI().table(str(folder / "tiny.npy"), str(folder / "t.csv"))


def test_table_writes_empty_cells_for_missing_values(folder: Path) -> None:
    np.save(folder / "flat.npy", np.full((200, 200), 1.0, dtype=np.float32))
    out = folder / "t.csv"
    cli.DoGScopeCLI().table(str(folder / "flat.npy"), str(out))
    row = next(csv.DictReader(out.open()))
    assert row["DoG_DarkBrightRatio_Image"] == ""


def test_read_image_without_tifffile_explains(
    folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setitem(__import__("sys").modules, "tifffile", None)
    with pytest.raises(SystemExit, match=r"dogscope\[io\]"):
        cli.read_image(folder / "x.tif")
