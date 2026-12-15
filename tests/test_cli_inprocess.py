"""
In-process tests for the cli module, so coverage sees the code that runs.
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd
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
    out = folder / "t.parquet"
    images = f"{folder / 'f0.npy'},{folder / 'f1.npy'}"
    cli.DoGScopeCLI().table(images, str(out), name="Actin", grid=2)
    assert "2 rows" in capsys.readouterr().out
    rows = pd.read_parquet(out)
    assert list(rows["FileName_Actin"]) == ["f0.npy", "f1.npy"]
    assert list(rows.ImageNumber) == [1, 2]


def test_table_writes_csv_when_asked(
    folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = folder / "t.csv"
    cli.DoGScopeCLI().table(
        f"{folder / 'f0.npy'},{folder / 'f1.npy'}",
        str(out),
        name="Actin",
        grid=2,
        output_format="csv",
    )
    assert "2 rows" in capsys.readouterr().out
    rows = pd.read_csv(out)
    assert list(rows["FileName_Actin"]) == ["f0.npy", "f1.npy"]


def test_table_rejects_an_unknown_format(folder: Path) -> None:
    with pytest.raises(SystemExit, match="output_format"):
        cli.DoGScopeCLI().table(
            str(folder / "f0.npy"), str(folder / "t.tsv"), output_format="tsv"
        )


def test_table_names_the_failing_file(folder: Path) -> None:
    np.save(folder / "tiny.npy", np.zeros((20, 20), dtype=np.float32))
    with pytest.raises(SystemExit, match=r"tiny\.npy: image too small"):
        cli.DoGScopeCLI().table(str(folder / "tiny.npy"), str(folder / "t.parquet"))


def test_table_writes_nan_for_missing_values(folder: Path) -> None:
    np.save(folder / "flat.npy", np.full((200, 200), 1.0, dtype=np.float32))
    out = folder / "t.parquet"
    cli.DoGScopeCLI().table(str(folder / "flat.npy"), str(out))
    row = pd.read_parquet(out).iloc[0]
    assert pd.isna(row["DoG_DarkBrightRatio_Image"])


@pytest.mark.parametrize("empty", [[], "", " , "])
def test_table_with_no_images_keeps_the_existing_output(
    folder: Path, empty: list[str] | str
) -> None:
    out = folder / "existing.csv"
    out.write_text("keep,me\n1,2\n")
    with pytest.raises(SystemExit, match="no input images"):
        cli.DoGScopeCLI().table(empty, str(out))
    assert out.read_text() == "keep,me\n1,2\n"


def test_table_with_no_images_does_not_create_the_output(folder: Path) -> None:
    out = folder / "new.csv"
    with pytest.raises(SystemExit, match="no input images"):
        cli.DoGScopeCLI().table([], str(out))
    assert not out.exists()


def test_fit_reference_with_no_images_keeps_the_existing_output(
    folder: Path,
) -> None:
    out = folder / "ref.json"
    out.write_text("{}")
    with pytest.raises(SystemExit, match="no input images"):
        cli.DoGScopeCLI().fit_reference([], str(out))
    assert out.read_text() == "{}"


def test_read_image_without_tifffile_explains(
    folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setitem(__import__("sys").modules, "tifffile", None)
    with pytest.raises(SystemExit, match=r"dogscope\[io\]"):
        cli.read_image(folder / "x.tif")
