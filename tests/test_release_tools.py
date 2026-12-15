"""
Tests for the release tooling that stamps a tag into the Cargo workspace.
"""

import importlib.util
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tools" / "sync_release_version.py"

spec = importlib.util.spec_from_file_location("sync_release_version", SCRIPT)
assert spec is not None
assert spec.loader is not None
sync = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sync)


@pytest.mark.parametrize(
    ("tag", "version"),
    [
        ("v1.2.3", "1.2.3"),
        ("1.2.3", "1.2.3"),
        ("v0.2.0-rc.1", "0.2.0-rc.1"),
        ("v1.0.0+build.5", "1.0.0+build.5"),
    ],
)
def test_valid_tags(tag: str, version: str) -> None:
    assert sync.version_from_tag(tag) == version


@pytest.mark.parametrize("tag", ["1.2", "vfoo", "v1.2.3.4", "", "v1.2.3 ", "latest"])
def test_invalid_tags_are_refused(tag: str) -> None:
    with pytest.raises(SystemExit, match="release tag must look like"):
        sync.version_from_tag(tag)


def test_only_the_first_version_line_is_rewritten() -> None:
    text = 'name = "x"\nversion = "0.1.0"\n[deps]\nversion = "1.0.0"\n'
    out = sync.VERSION_PATTERN.sub('version = "2.0.0"', text, count=1)
    assert out == 'name = "x"\nversion = "2.0.0"\n[deps]\nversion = "1.0.0"\n'


def workspace_copy(tmp_path: Path) -> Path:
    work = tmp_path / "ws"
    shutil.copytree(ROOT / "crates", work / "crates")
    for name in ("Cargo.toml", "Cargo.lock"):
        shutil.copy(ROOT / name, work / name)
    return work


def run_sync(work: Path, *args: str) -> subprocess.CompletedProcess[str]:
    env = {**os.environ, "CARGO_NET_OFFLINE": "true"}
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        cwd=work,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def lock_packages(lock: Path) -> dict[str, str]:
    text = lock.read_text()
    return dict(re.findall(r'name = "([^"]+)"\nversion = "([^"]+)"', text))


@pytest.mark.skipif(shutil.which("cargo") is None, reason="cargo is not installed")
def test_stamping_changes_only_this_workspace(tmp_path: Path) -> None:
    work = workspace_copy(tmp_path)
    before = lock_packages(work / "Cargo.lock")
    current = before["dogscope_core"]

    mismatch = run_sync(work, "v9.9.9", "--check")
    assert mismatch.returncode != 0
    assert "does not match package version" in mismatch.stderr

    assert run_sync(work, f"v{current}", "--check").returncode == 0

    stamped = run_sync(work, "v9.9.9-rc.2")
    assert stamped.returncode == 0, stamped.stderr
    after = lock_packages(work / "Cargo.lock")
    ours = {name for name in before if name.startswith("dogscope_")}
    assert ours == {"dogscope_core", "dogscope_python", "dogscope_wasm"}
    assert {after[name] for name in ours} == {"9.9.9-rc.2"}
    # every third-party dependency stays at its tested version
    assert {n: v for n, v in after.items() if n not in ours} == {
        n: v for n, v in before.items() if n not in ours
    }
    assert run_sync(work, "v9.9.9-rc.2", "--check").returncode == 0


@pytest.mark.skipif(shutil.which("cargo") is None, reason="cargo is not installed")
def test_bad_tag_does_not_touch_files(tmp_path: Path) -> None:
    work = workspace_copy(tmp_path)
    before = (work / "Cargo.toml").read_text(), (work / "Cargo.lock").read_text()
    result = run_sync(work, "not-a-version")
    assert result.returncode != 0
    assert before == (
        (work / "Cargo.toml").read_text(),
        (work / "Cargo.lock").read_text(),
    )
