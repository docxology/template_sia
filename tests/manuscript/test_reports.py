"""Tests for reports helpers."""

from __future__ import annotations

import shutil
from collections.abc import Callable
from pathlib import Path

import pytest
from infrastructure.rendering.manuscript_injection import substitute_manuscript_text
from template_sia.loop.loop import build_run_config, run_sia_loop_project
from template_sia.loop.loop_config import load_sia_settings
from template_sia.manuscript.reports import compute_variables, figure_sections, format_metric

PROJECT_ROOT = Path(__file__).resolve().parent.parent

Copy = Callable[[Path], Path]


def test_format_metric_variants():
    assert format_metric(None) == "0"
    assert format_metric(0.75) == "0.7500"
    assert format_metric("custom") == "custom"


def test_format_metric_integer():
    """Integers are formatted with 4 decimal places like floats."""
    assert format_metric(1) == "1.0000"
    assert format_metric(0) == "0.0000"


def test_build_run_config_llm_override():
    config = build_run_config(PROJECT_ROOT, live=True)
    assert config.live is True


def test_compute_variables_empty_metrics(tmp_path: Path, copy_project_sandbox: Copy):
    project = tmp_path / "proj"
    copy_project_sandbox(project)
    if (project / "output").exists():
        shutil.rmtree(project / "output")
    run_sia_loop_project(project, live=False)
    variables = compute_variables(project)
    assert int(variables["SIA_GENERATION_COUNT"]) >= 1


def test_load_sia_settings_empty_yaml(tmp_path: Path):
    """An absent or empty config.yaml returns safe defaults."""
    # No manuscript/config.yaml exists — _load_yaml_mapping returns {} and
    # all settings fall back to their coded defaults.
    settings = load_sia_settings(tmp_path)
    assert settings.task_name == "mini_classify"
    assert settings.max_generations == 3
    assert settings.live is False
    assert settings.run_id == 1
    assert settings.target_timeout_sec == 60
    assert settings.llm_model == ""


def test_load_sia_settings_non_dict_yaml(tmp_path: Path):
    """A config.yaml whose root is a list (not a mapping) returns safe defaults."""
    cfg = tmp_path / "manuscript" / "config.yaml"
    cfg.parent.mkdir(parents=True)
    cfg.write_text("- item1\n- item2\n", encoding="utf-8")
    settings = load_sia_settings(tmp_path)
    assert settings.task_name == "mini_classify"
    assert settings.live is False


def test_figure_sections_rebase_only_images_and_keep_attributes(tmp_path: Path) -> None:
    source = tmp_path / "manuscript/02_methodology.md"
    source.parent.mkdir()
    original = (
        "See `../output/figures/example.png`.\n"
        "![{{CAPTION}}](../output/figures/example.png){#fig:example width=60%}\n"
        "![Remote](https://example.org/figure.png)\n"
    )
    source.write_text(original, encoding="utf-8")
    with pytest.raises(ValueError, match="CAPTION"):
        figure_sections(tmp_path, {}, substitute_manuscript_text)
    sections = figure_sections(tmp_path, {"CAPTION": "Example"}, substitute_manuscript_text)
    assert sections[tmp_path / "output/manuscript" / source.name] == (
        "See `../output/figures/example.png`.\n"
        "![Example](../figures/example.png){#fig:example width=60%}\n"
        "![Remote](https://example.org/figure.png)\n"
    )
    assert source.read_text(encoding="utf-8") == original


def test_figure_sections_match_fresh_replay_inputs() -> None:
    root = Path(__file__).resolve().parents[2]
    sections = figure_sections(root, compute_variables(root), substitute_manuscript_text)
    assert {p.name for p in sections} == {"02_methodology.md", "03_results.md"}
    for path, text in sections.items():
        assert path.read_text(encoding="utf-8") == text
