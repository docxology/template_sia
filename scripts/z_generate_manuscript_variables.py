#!/usr/bin/env python3
"""Write manuscript variables from SIA loop outputs."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
MONOREPO_ROOT = PROJECT_ROOT.parents[2]
for path in (PROJECT_ROOT, PROJECT_ROOT / "src"):
    text = str(path)
    if text not in sys.path:
        sys.path.insert(0, text)
# WHY: only the monorepo checkout provides Layer-1 source next to the project;
# appending keeps an unrelated ancestor from shadowing the installed SDK or stdlib.
if (MONOREPO_ROOT / "infrastructure").is_dir():
    text = str(MONOREPO_ROOT)
    if text not in sys.path:
        sys.path.append(text)

from infrastructure.core.files.secure_write import atomic_write_text_confined
from infrastructure.rendering.manuscript_injection import substitute_manuscript_text, write_resolved_manuscript_tree

from template_sia.loop.loop_config import load_sia_settings
from template_sia.manuscript.reports import compute_variables, figure_sections, write_manuscript_variables


def main() -> int:
    """CLI entry point."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--figure-sections-only", action="store_true",
        help="Refresh only figure-bearing pages from the saved run, preserving other outputs.",
    )
    args = parser.parse_args()
    settings = load_sia_settings(PROJECT_ROOT)
    summary = PROJECT_ROOT / "output" / "runs" / f"run_{settings.run_id}" / "run_summary.json"
    if not summary.is_file():
        raise FileNotFoundError(
            f"Missing {summary.relative_to(PROJECT_ROOT)} — run scripts/run_sia_loop.py first."
        )
    variables = compute_variables(PROJECT_ROOT)
    sections = figure_sections(PROJECT_ROOT, variables, substitute_manuscript_text)
    if not args.figure_sections_only:
        variables_path = write_manuscript_variables(PROJECT_ROOT)
        write_resolved_manuscript_tree(PROJECT_ROOT, variables)
        print(variables_path)
    elif not sections:
        raise ValueError("no authored figure sections found")
    for target, text in sections.items():
        atomic_write_text_confined(PROJECT_ROOT, target, text)
        print(target)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
