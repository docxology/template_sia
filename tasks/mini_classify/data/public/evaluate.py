#!/usr/bin/env python3
"""Evaluate mini_classify predictions against private labels."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

VALID_LABELS = frozenset({"positive", "negative"})


def _load_rows(path: Path, *, kind: str) -> dict[str, str]:
    """Load unique id/label rows and reject malformed inputs."""
    rows: dict[str, str] = {}
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None or not {"id", "label"}.issubset(reader.fieldnames):
            raise ValueError(f"{kind} CSV must contain id and label columns")
        for row in reader:
            row_id = (row.get("id") or "").strip()
            label = (row.get("label") or "").strip()
            if not row_id:
                raise ValueError(f"{kind} CSV contains an empty id")
            if row_id in rows:
                raise ValueError(f"{kind} CSV contains duplicate id {row_id!r}")
            if label not in VALID_LABELS:
                raise ValueError(f"{kind} CSV contains unsupported label {label!r} for id {row_id!r}")
            rows[row_id] = label
    return rows


def load_labels(path: Path) -> dict[str, str]:
    """Load labels from a file."""
    return _load_rows(path, kind="labels")


def load_predictions(path: Path) -> dict[str, str]:
    """Load predictions from a file."""
    return _load_rows(path, kind="predictions")


def accuracy(truth: dict[str, str], predicted: dict[str, str]) -> tuple[float, int]:
    """Score the full truth set; mismatched id sets fail closed."""
    if not truth:
        raise ValueError("truth labels are empty")
    missing = sorted(set(truth) - set(predicted))
    unexpected = sorted(set(predicted) - set(truth))
    if missing or unexpected:
        details = []
        if missing:
            details.append(f"missing predictions for {', '.join(missing)}")
        if unexpected:
            details.append(f"unexpected prediction ids {', '.join(unexpected)}")
        raise ValueError("; ".join(details))
    correct = sum(1 for key, label in truth.items() if predicted[key] == label)
    return correct / len(truth), len(truth)


def main() -> int:
    """CLI entry point."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gen-dir", type=Path, required=True)
    args = parser.parse_args()
    gen_dir = args.gen_dir.resolve()
    task_root = Path(__file__).resolve().parents[2]
    predictions_path = gen_dir / "working" / "predictions.csv"
    if not predictions_path.is_file():
        raise SystemExit(f"Missing predictions: {predictions_path}")
    try:
        truth = load_labels(task_root / "data" / "private" / "labels.csv")
        predicted = load_predictions(predictions_path)
        value, n_samples = accuracy(truth, predicted)
    except ValueError as exc:
        raise SystemExit(f"Invalid predictions: {exc}") from exc
    payload = {
        "metric_name": "accuracy",
        "metric_value": value,
        "n_samples": n_samples,
    }
    out = gen_dir / "results.json"
    out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
