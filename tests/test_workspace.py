"""Check the workspace contract with temporary, non-research files."""

import hashlib
import json
from pathlib import Path

import pytest

from numerical_asr_fidelity.workspace import FOLDERS, validate


@pytest.fixture
def layout(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Path]:
    monkeypatch.delenv("NUMERICAL_ASR_DATA_ROOT", raising=False)
    repo = tmp_path / "repo"
    root = tmp_path / "external"
    (repo / "configs").mkdir(parents=True)
    for name in FOLDERS:
        (root / name).mkdir(parents=True)
    contents = b"temporary engineering fixture"
    (root / "references" / "memo.md").write_bytes(contents)
    (repo / "configs" / "workspace.toml").write_text(
        'project = "numerical-asr-fidelity"\nstatus = "setup"\n'
        '[reference]\nfile = "memo.md"\n'
        f'sha256 = "{hashlib.sha256(contents).hexdigest()}"\n',
        encoding="utf-8",
    )
    (repo / ".local.toml").write_text(f"data_root = {json.dumps(str(root))}", encoding="utf-8")
    return repo, root


def test_valid_layout(layout):
    repo, root = layout
    assert validate(repo) == root.resolve()


def test_override(layout, monkeypatch):
    repo, root = layout
    (repo / ".local.toml").unlink()
    monkeypatch.setenv("NUMERICAL_ASR_DATA_ROOT", str(root))
    assert validate(repo) == root.resolve()


@pytest.mark.parametrize("location", [".", "", "relative/subdir"])
def test_invalid_override(layout, monkeypatch, location):
    repo, _ = layout
    monkeypatch.setenv("NUMERICAL_ASR_DATA_ROOT", location)
    with pytest.raises(ValueError, match="absolute"):
        validate(repo)


def test_reject_nested_data(layout, monkeypatch):
    repo, _ = layout
    monkeypatch.setenv("NUMERICAL_ASR_DATA_ROOT", str(repo / "data"))
    with pytest.raises(ValueError, match="separate"):
        validate(repo)


def test_missing_directory_stays_missing(layout):
    repo, root = layout
    (root / "runs").rmdir()
    with pytest.raises(ValueError, match="directory"):
        validate(repo)
    assert not (root / "runs").exists()


def test_changed_reference(layout):
    repo, root = layout
    (root / "references" / "memo.md").write_bytes(b"changed")
    with pytest.raises(ValueError, match="digest mismatch"):
        validate(repo)


def test_reject_path_escape(layout):
    repo, _ = layout
    file = repo / "configs" / "workspace.toml"
    file.write_text(file.read_text().replace("memo.md", "../memo.md"))
    with pytest.raises(ValueError, match="without a path"):
        validate(repo)
