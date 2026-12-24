"""Regression tests for the mini_classify evaluator contract."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
EVALUATE = PROJECT_ROOT / "tasks" / "mini_classify" / "data" / "public" / "evaluate.py"
COMPLETE = [
    ("0", "negative"),
    ("1", "positive"),
    ("2", "negative"),
    ("3", "positive"),
    ("4", "negative"),
    ("5", "positive"),
]


def _write_predictions(gen_dir: Path, rows: list[tuple[str, str]] | list[list[str]]) -> None:
    working = gen_dir / "working"
    working.mkdir(parents=True, exist_ok=True)
    lines = ["id,label", *(f"{row_id},{label}" for row_id, label in rows)]
    (working / "predictions.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")


def _run_evaluator(gen_dir: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(EVALUATE), "--gen-dir", str(gen_dir)],
        capture_output=True,
        text=True,
        check=False,
    )


def test_complete_correct_predictions_score_one_point_zero(tmp_path: Path) -> None:
    gen_dir = tmp_path / "gen"
    _write_predictions(gen_dir, COMPLETE)
    proc = _run_evaluator(gen_dir)
    assert proc.returncode == 0, proc.stderr
    payload = json.loads((gen_dir / "results.json").read_text(encoding="utf-8"))
    assert payload == {"metric_name": "accuracy", "metric_value": 1.0, "n_samples": 6}


def test_missing_prediction_rows_fail_closed(tmp_path: Path) -> None:
    gen_dir = tmp_path / "gen"
    _write_predictions(gen_dir, COMPLETE[:1])
    proc = _run_evaluator(gen_dir)
    assert proc.returncode != 0
    assert "missing predictions" in proc.stderr
    assert not (gen_dir / "results.json").exists()


def test_extra_prediction_row_fails_closed(tmp_path: Path) -> None:
    gen_dir = tmp_path / "gen"
    _write_predictions(gen_dir, [*COMPLETE, ("99", "positive")])
    proc = _run_evaluator(gen_dir)
    assert proc.returncode != 0
    assert "unexpected prediction ids" in proc.stderr
    assert not (gen_dir / "results.json").exists()


def test_duplicate_prediction_ids_fail_closed(tmp_path: Path) -> None:
    gen_dir = tmp_path / "gen"
    _write_predictions(gen_dir, [*COMPLETE, ("0", "negative")])
    proc = _run_evaluator(gen_dir)
    assert proc.returncode != 0
    assert "duplicate id" in proc.stderr
    assert not (gen_dir / "results.json").exists()


@pytest.mark.parametrize("label", ["maybe", "", "POSITIVE"])
def test_unsupported_prediction_label_fails_closed(tmp_path: Path, label: str) -> None:
    gen_dir = tmp_path / "gen"
    rows = [(row_id, label if row_id == "0" else row_label) for row_id, row_label in COMPLETE]
    _write_predictions(gen_dir, rows)
    proc = _run_evaluator(gen_dir)
    assert proc.returncode != 0
    assert "unsupported label" in proc.stderr
    assert not (gen_dir / "results.json").exists()