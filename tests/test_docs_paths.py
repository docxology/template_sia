"""Regression checks that standalone documentation relative links resolve."""

from __future__ import annotations

import re
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
_SKIPPED_PARTS = {".git", ".venv", "_template_resources", "output", ".pytest_cache", "__pycache__"}
_LINK = re.compile(r"\[[^\]]*\]\(([^)]+)\)")


def _standalone_markdown() -> list[Path]:
    return sorted(
        path
        for path in PROJECT_ROOT.rglob("*.md")
        if not _SKIPPED_PARTS.intersection(path.relative_to(PROJECT_ROOT).parts)
    )


def test_relative_markdown_links_resolve() -> None:
    broken: list[str] = []
    for path in _standalone_markdown():
        for match in _LINK.finditer(path.read_text(encoding="utf-8")):
            target = match.group(1).strip()
            if not target or target.startswith(("#", "http://", "https://", "mailto:")):
                continue
            target = target.split("#", 1)[0].strip()
            if not target or target.startswith("<") or "{" in target:
                continue
            if not (path.parent / target).resolve().exists():
                broken.append(f"{path.relative_to(PROJECT_ROOT)}: {target}")
    assert not broken, "Broken relative links:\n" + "\n".join(broken)


def test_standalone_source_and_metadata_have_no_stale_references() -> None:
    forbidden = ("src." + "figures", "projects/templates/" + "template_sia/")
    roots = (
        PROJECT_ROOT / "src" / "template_sia",
        PROJECT_ROOT / "data",
        PROJECT_ROOT / "scripts",
        PROJECT_ROOT / "output" / "figures",
    )
    offenders: list[str] = []
    for root in roots:
        for path in sorted(root.rglob("*")):
            if not path.is_file() or path.suffix not in {".py", ".md", ".yaml", ".yml", ".json"}:
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            for token in forbidden:
                if token in text:
                    offenders.append(f"{path.relative_to(PROJECT_ROOT)}: {token}")
    assert not offenders, "Stale standalone references:\n" + "\n".join(offenders)