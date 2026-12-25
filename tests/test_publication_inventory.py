"""Keep the publication/export inventories bound to the current standalone tree."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from pathlib import Path

import pytest
from infrastructure.project._exemplar_export_policy import is_clean_resource_path, is_clean_source_path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
_PUBLICATION_TREE = ".template-publication-tree.json"
_EXPORT_MANIFEST = ".template-export.json"


def _clean_tracked_files() -> set[str]:
    git = shutil.which("git")
    if git is None:
        pytest.skip("git is required to enumerate tracked standalone files")
    output = subprocess.check_output(
        [git, "ls-files", "--cached", "--others", "--exclude-standard", "--", "."],
        cwd=PROJECT_ROOT,
        text=True,
    )
    return {
        relative
        for relative in output.splitlines()
        if relative and _is_clean(relative)
    }


def _is_clean(relative: str) -> bool:
    path = Path(relative)
    if path.parts[:2] == ("_template_resources", "infrastructure"):
        return is_clean_resource_path(path, "infrastructure")
    return is_clean_source_path(path)


def _mode(path: Path) -> int:
    return 0o755 if path.stat().st_mode & 0o111 else 0o644


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_publication_tree_inventory_matches_current_files() -> None:
    expected = _clean_tracked_files() - {_PUBLICATION_TREE}
    payload = json.loads((PROJECT_ROOT / _PUBLICATION_TREE).read_text(encoding="utf-8"))
    files = payload["files"]

    assert set(files) == expected
    for relative, record in files.items():
        path = PROJECT_ROOT / relative
        assert path.is_file(), f"missing recorded file: {relative}"
        assert record["sha256"] == _sha256(path), f"stale hash: {relative}"
        assert record["mode"] == _mode(path), f"stale mode: {relative}"
    assert "src/__init__.py" not in files
    assert ".github/workflows/ci.yml" in files
    assert "tests/test_evaluate.py" in files


def test_export_manifest_matches_current_files() -> None:
    expected = _clean_tracked_files() - {_PUBLICATION_TREE, _EXPORT_MANIFEST}
    payload = json.loads((PROJECT_ROOT / _EXPORT_MANIFEST).read_text(encoding="utf-8"))
    files = payload["files"]

    assert set(files) == expected
    for relative, digest in files.items():
        path = PROJECT_ROOT / relative
        assert path.is_file(), f"missing recorded file: {relative}"
        assert digest == _sha256(path), f"stale hash: {relative}"
    assert "src/__init__.py" not in files
    assert ".github/workflows/ci.yml" in files
    assert "tests/test_evaluate.py" in files