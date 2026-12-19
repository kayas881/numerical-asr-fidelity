"""Validate the local layout without creating files or loading any research data."""

import argparse
import hashlib
import os
from pathlib import Path
import sys
import tomllib

FOLDERS = ("references", "inputs", "artifacts", "runs")


def find_data_root(repo: Path) -> Path:
    """Prefer a per-process override, then the ignored machine-local file."""
    value = os.environ.get("NUMERICAL_ASR_DATA_ROOT")
    if value is None:
        with (repo / ".local.toml").open("rb") as stream:
            value = tomllib.load(stream).get("data_root")
    if not isinstance(value, str) or not Path(value).is_absolute():
        raise ValueError("Set an absolute data_root in .local.toml or NUMERICAL_ASR_DATA_ROOT")
    return Path(value).resolve()


def validate(repo: Path) -> Path:
    """Check paths and the memo receipt only. No inference or experiment I/O."""
    repo = repo.resolve()
    with (repo / "configs" / "workspace.toml").open("rb") as stream:
        config = tomllib.load(stream)
    if config.get("project") != "numerical-asr-fidelity" or config.get("status") != "setup":
        raise ValueError("Expected the numerical-asr-fidelity setup configuration")
    root = find_data_root(repo)
    if root.is_relative_to(repo) or repo.is_relative_to(root):
        raise ValueError("Keep the repository and data root separate")
    for name in FOLDERS:
        folder = root / name
        if not folder.is_dir() or folder.resolve() != folder:
            raise ValueError(f"Missing or redirected directory: {folder}")

    reference = config["reference"]
    filename = reference["file"]
    if not isinstance(filename, str) or Path(filename).name != filename or not filename.endswith(".md"):
        raise ValueError("Expected a Markdown filename without a path")
    source = root / "references" / filename
    if not source.is_file() or source.resolve() != source:
        raise ValueError("Missing or redirected feasibility memo")
    with source.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if digest != reference["sha256"]:
        raise ValueError("Feasibility memo digest mismatch. Preserve the original receipt.")
    return root


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    args = parser.parse_args()
    try:
        root = validate(args.repo)
    except (OSError, KeyError, ValueError, TypeError) as error:
        print(f"Workspace check failed: {error}", file=sys.stderr)
        return 1
    print(f"Verified the local layout and memo SHA-256 in {root}")
    print("Layout check only. No study has been run.")
    return 0
