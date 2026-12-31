"""Subprocess tests for project analysis scripts."""

from __future__ import annotations

import os
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
REPO_ROOT = PROJECT_ROOT.parents[2]


def _script_env() -> dict[str, str]:
    env = os.environ.copy()
    # Only a monorepo checkout has Layer-1 source next to the project; never
    # point PYTHONPATH at an unrelated standalone ancestor.
    if (REPO_ROOT / "infrastructure").is_dir():
        env["PYTHONPATH"] = str(REPO_ROOT)
    else:
        env.pop("PYTHONPATH", None)
    return env


@pytest.mark.slow
def test_run_sia_loop_script(tmp_path: Path):
    import shutil

    project = tmp_path / "proj"
    shutil.copytree(PROJECT_ROOT, project)
    if (project / "output").exists():
        shutil.rmtree(project / "output")
    proc = subprocess.run(
        [
            sys.executable,
            str(project / "scripts" / "run_sia_loop.py"),
            "--project-root",
            str(project),
        ],
        cwd=str(REPO_ROOT),
        env=_script_env(),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert (project / "output" / "runs" / "run_1" / "run_summary.json").is_file()


def test_generate_manuscript_variables_script(
    tmp_path: Path,
    copy_project_sandbox: Callable[[Path], Path],
):
    project = copy_project_sandbox(tmp_path / "proj")
    run_proc = subprocess.run(
        [sys.executable, str(project / "scripts" / "run_sia_loop.py"), "--project-root", str(project)],
        cwd=str(REPO_ROOT),
        env=_script_env(),
        capture_output=True,
        text=True,
        check=False,
    )
    assert run_proc.returncode == 0, run_proc.stderr
    proc = subprocess.run(
        [sys.executable, str(project / "scripts" / "z_generate_manuscript_variables.py")],
        cwd=str(REPO_ROOT),
        env=_script_env(),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert (project / "output" / "data" / "manuscript_variables.json").is_file()
    pages = project / "output/manuscript"
    for page in ("02_methodology.md", "03_results.md"):
        assert "](../figures/" in (pages / page).read_text(encoding="utf-8")
    sentinel = pages / "README.md"
    sentinel.write_text("Preserve this guide.", encoding="utf-8")
    (pages / "03_results.md").unlink()
    subprocess.run(
        [sys.executable, str(project / "scripts/z_generate_manuscript_variables.py"), "--figure-sections-only"],
        cwd=project, env=_script_env(), check=True, capture_output=True,
    )
    assert sentinel.read_text(encoding="utf-8") == "Preserve this guide."
    assert "](../figures/" in (pages / "03_results.md").read_text(encoding="utf-8")


def test_hydration_uses_configured_run_id(
    tmp_path: Path,
    copy_project_sandbox: Callable[[Path], Path],
):
    project = copy_project_sandbox(tmp_path / "proj")
    config = project / "docs" / "manuscript" / "config.yaml"
    config.write_text(
        config.read_text(encoding="utf-8").replace("    run_id: 1\n", "    run_id: 2\n"),
        encoding="utf-8",
    )

    run_proc = subprocess.run(
        [sys.executable, str(project / "scripts" / "run_sia_loop.py"), "--project-root", str(project)],
        cwd=str(project),
        env=_script_env(),
        capture_output=True,
        text=True,
        check=False,
    )
    assert run_proc.returncode == 0, run_proc.stderr
    assert (project / "output" / "runs" / "run_2" / "run_summary.json").is_file()

    hydrate_proc = subprocess.run(
        [sys.executable, str(project / "scripts" / "z_generate_manuscript_variables.py")],
        cwd=str(project),
        env=_script_env(),
        capture_output=True,
        text=True,
        check=False,
    )
    assert hydrate_proc.returncode == 0, hydrate_proc.stderr
    assert (project / "output" / "data" / "manuscript_variables.json").is_file()


def test_hydration_missing_summary_names_configured_run(
    tmp_path: Path,
    copy_project_sandbox: Callable[[Path], Path],
):
    project = copy_project_sandbox(tmp_path / "proj")
    config = project / "docs" / "manuscript" / "config.yaml"
    config.write_text(
        config.read_text(encoding="utf-8").replace("    run_id: 1\n", "    run_id: 2\n"),
        encoding="utf-8",
    )

    proc = subprocess.run(
        [sys.executable, str(project / "scripts" / "z_generate_manuscript_variables.py")],
        cwd=str(project),
        env=_script_env(),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode != 0
    assert "output/runs/run_2/run_summary.json" in proc.stderr


def test_scripts_do_not_import_decoy_ancestor(
    tmp_path: Path,
    copy_project_sandbox: Callable[[Path], Path],
):
    decoy_root = tmp_path
    (decoy_root / "infrastructure").mkdir()
    (decoy_root / "infrastructure" / "__init__.py").write_text(
        "raise ImportError('decoy infrastructure must not load')\n", encoding="utf-8"
    )
    (decoy_root / "json.py").write_text("raise ImportError('decoy json must not load')\n", encoding="utf-8")
    project = copy_project_sandbox(decoy_root / "a" / "b" / "proj")

    run_proc = subprocess.run(
        [sys.executable, str(project / "scripts" / "run_sia_loop.py"), "--project-root", str(project)],
        cwd=str(project),
        env=_script_env(),
        capture_output=True,
        text=True,
        check=False,
    )
    assert run_proc.returncode == 0, run_proc.stderr
    assert (project / "output" / "runs" / "run_1" / "run_summary.json").is_file()

    hydrate_proc = subprocess.run(
        [sys.executable, str(project / "scripts" / "z_generate_manuscript_variables.py")],
        cwd=str(project),
        env=_script_env(),
        capture_output=True,
        text=True,
        check=False,
    )
    assert hydrate_proc.returncode == 0, hydrate_proc.stderr
