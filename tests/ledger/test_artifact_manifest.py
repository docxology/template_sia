"""Tests for artifact manifest writer."""

from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

from template_sia.ledger.artifact_manifest import (
    ArtifactManifestEntry,
    collect_run_artifact_paths,
    compute_sha256,
    write_artifact_manifest,
    validate_artifact_manifest,
)
from template_sia.loop.loop import run_sia_loop_project

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_collect_run_artifact_paths_after_loop(tmp_path: Path, copy_project_sandbox) -> None:
    project = copy_project_sandbox(tmp_path / "project")
    run_sia_loop_project(project, live=False)
    paths = collect_run_artifact_paths(project, run_id=1)
    assert any(path.name == "run_summary.json" for path in paths)
    manifest_path = write_artifact_manifest(project, paths)
    payload = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert payload["entries"]
    rel_paths = {entry["path"] for entry in payload["entries"]}
    assert "output/runs/run_1/run_summary.json" in rel_paths
    assert "output/reports/artifact_manifest.json" not in rel_paths


def test_write_artifact_manifest_deduplicates_paths(tmp_path: Path) -> None:
    """Passing the same path twice must yield only one manifest entry."""
    present = tmp_path / "output" / "data" / "vars.json"
    present.parent.mkdir(parents=True)
    present.write_text("{}", encoding="utf-8")
    manifest_path = write_artifact_manifest(tmp_path, [present, present])
    payload = json.loads(manifest_path.read_text(encoding="utf-8"))
    rel_paths = [entry["path"] for entry in payload["entries"]]
    assert rel_paths.count("output/data/vars.json") == 1


def test_write_artifact_manifest_outside_root_path(tmp_path: Path) -> None:
    """A path outside the project root is stored as an absolute string (not relative)."""
    # This exercises the except ValueError branch in _relative_path.
    outside = tmp_path / "outside_root.json"
    outside.write_text("{}", encoding="utf-8")
    project = tmp_path / "project"
    project.mkdir()
    manifest_path = write_artifact_manifest(project, [outside])
    payload = json.loads(manifest_path.read_text(encoding="utf-8"))
    # The entry is still recorded — just with a non-relative path string.
    assert len(payload["entries"]) == 1
    # The path stored must be the absolute string, not a relative one.
    stored = payload["entries"][0]["path"]
    assert stored == str(outside)


def test_compute_sha256_deterministic(tmp_path: Path) -> None:
    """SHA-256 of the same content is stable across calls."""
    f = tmp_path / "data.txt"
    f.write_text("hello world", encoding="utf-8")
    assert compute_sha256(f) == compute_sha256(f)
    # Known SHA-256 for b"hello world"
    import hashlib

    expected = hashlib.sha256(b"hello world").hexdigest()
    assert compute_sha256(f) == expected


def test_artifact_manifest_entry_timestamp_set() -> None:
    """ArtifactManifestEntry auto-populates a non-empty ISO timestamp."""
    entry = ArtifactManifestEntry(
        path="output/foo.json",
        size_bytes=10,
        sha256="abc",
        stage_num=1,
        stage_name="test",
        contract_match=True,
    )
    assert entry.timestamp  # non-empty
    assert entry.timestamp == "not-recorded (set SOURCE_DATE_EPOCH)" or "T" in entry.timestamp


def test_artifact_manifest_rejects_path_traversal_and_duplicate_rows() -> None:
    payload = {
        "entries": [
            {"path": "../secret", "size_bytes": 1, "sha256": "0" * 64},
            {"path": "../secret", "size_bytes": 1, "sha256": "0" * 64},
        ]
    }

    issues = validate_artifact_manifest(payload)

    assert any("unsafe path" in issue for issue in issues)
    assert any("duplicates" in issue for issue in issues)


def test_published_manifest_matches_the_actual_files() -> None:
    root = Path(__file__).resolve().parents[2]
    manifest = root / "output/reports/artifact_manifest.json"
    payload = json.loads(manifest.read_text(encoding="utf-8"))
    assert not validate_artifact_manifest(payload, project_root=root)
    report_path = manifest.with_name("validation_report.json")
    report = json.loads(report_path.read_bytes())
    assert report["checks"]["Artifact manifest"] is True
    assert all(passed is True for passed in report["checks"].values())
    receipt = json.loads(manifest.with_name("rendered_provenance.json").read_bytes())
    for name, path in (("artifact_manifest", manifest), ("validation_report", report_path)):
        expected = {
            "path": path.relative_to(root).as_posix(),
            "size_bytes": path.stat().st_size,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        }
        assert receipt["evidence_files"][name] == expected
        if name == "artifact_manifest":
            assert report["validated_inputs"][name] == expected
    assert report["validated_inputs"]["fingerprints"] == receipt["fingerprints"]
    paths = {row["path"] for row in payload["entries"]}
    controls = {
        f"output/reports/{name}" for name in (
            "artifact_manifest.json", "evidence_registry.json", "output_statistics.json", "output_statistics.txt",
            "rendered_provenance.json", "validation_report.json", "validation_report.md",
        )
    }
    if (root / ".git").exists():
        listing = subprocess.check_output(["git", "-C", str(root), "ls-files", "-z", "--", "output/"])
        tracked = {name.decode("utf-8") for name in listing.split(b"\0") if name}
    else:
        tracked = {p.relative_to(root).as_posix() for p in (root / "output").rglob("*") if p.is_file()}
    assert paths == tracked - controls
    assert payload["inventory_mode"] == "stable-shippable-output-v1"
    statistics = json.loads((root / "output/reports/output_statistics.json").read_text(encoding="utf-8"))
    assert statistics["total_files"] == len(paths)
    assert f"Total Files: {len(paths)}" in (root / "output/reports/output_statistics.txt").read_text().splitlines()
    assert {
        "output/figures/figure_registry.json",
        "output/manuscript/02_methodology.md",
        "output/manuscript/03_results.md",
        "output/reports/test_results.json",
        "output/reports/test_results.md",
    } <= paths


def test_snapshot_validation_reads_bytes_even_for_an_all_pass_manifest(tmp_path: Path) -> None:
    path = tmp_path / "output/report.md"
    path.parent.mkdir()
    path.write_bytes(b"first")
    manifest = write_artifact_manifest(tmp_path, [path])
    payload = json.loads(manifest.read_text(encoding="utf-8"))
    assert validate_artifact_manifest(payload, project_root=tmp_path) == ()
    path.write_bytes(b"other")
    assert validate_artifact_manifest(payload, project_root=tmp_path) == ("changed digest: output/report.md",)
    path.write_bytes(b"shorter")
    assert "changed size: output/report.md" in validate_artifact_manifest(payload, project_root=tmp_path)
    path.unlink()
    assert "missing artifact: output/report.md" in validate_artifact_manifest(payload, project_root=tmp_path)
    path.symlink_to(manifest)
    assert "unsafe snapshot path: output/report.md" in validate_artifact_manifest(payload, project_root=tmp_path)
    payload["entries"][0]["path"] = "output/reports/artifact_manifest.json"
    assert any("unsafe snapshot path" in issue for issue in validate_artifact_manifest(payload, project_root=tmp_path))
