"""Offline checks for the vendored Docker reference assets.

The standalone checkout vendors template infrastructure under
``_template_resources/infrastructure``. The Dockerfile and Compose file are
reference assets for the canonical ``<project>/infrastructure/docker`` layout;
these tests verify the dependency COPY inputs and the documented materialized
build context without Docker or network access.
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]
REFERENCE_DOCKER = PROJECT_ROOT / "_template_resources" / "infrastructure" / "docker"
COMPOSE_PATH = REFERENCE_DOCKER / "docker-compose.yml"
DOCKERFILE_PATH = REFERENCE_DOCKER / "Dockerfile"
README_PATH = REFERENCE_DOCKER / "README.md"
REQUIRED_COPY_INPUTS = ("pyproject.toml", "uv.lock", ".python-version")
SERVICE_NAME = "research-template"


def _dockerfile_instructions(path: Path) -> list[tuple[str, list[str]]]:
    """Return ``(INSTRUCTION, args)`` pairs with line continuations joined."""
    instructions: list[tuple[str, list[str]]] = []
    logical = ""
    for raw in path.read_text(encoding="utf-8").splitlines():
        stripped = raw.strip()
        if not logical and (not stripped or stripped.startswith("#")):
            continue
        if stripped.endswith("\\"):
            logical += stripped[:-1].rstrip() + " "
            continue
        logical += stripped
        parts = logical.split()
        logical = ""
        if parts:
            instructions.append((parts[0].upper(), parts[1:]))
    if logical.strip():
        parts = logical.split()
        instructions.append((parts[0].upper(), parts[1:]))
    return instructions


def _dependency_copy_sources(path: Path) -> list[str]:
    """Extract source operands from the Dockerfile dependency-layer COPY."""
    for instruction, args in _dockerfile_instructions(path):
        if instruction != "COPY":
            continue
        operands = [arg for arg in args if not arg.startswith("--")]
        sources = operands[:-1]
        if "pyproject.toml" in sources:
            return sources
    raise AssertionError("Dockerfile has no dependency-layer COPY instruction")


def _compose_service(path: Path) -> dict[str, object]:
    compose = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert isinstance(compose, dict)
    services = compose["services"]
    assert isinstance(services, dict)
    service = services[SERVICE_NAME]
    assert isinstance(service, dict)
    return service


def _materialize(project: Path, *, include_inputs: bool = True) -> Path:
    """Copy the checked-in reference assets into the canonical layout."""
    docker_dir = project / "infrastructure" / "docker"
    docker_dir.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(REFERENCE_DOCKER, docker_dir)
    if include_inputs:
        for name in REQUIRED_COPY_INPUTS:
            shutil.copy2(PROJECT_ROOT / name, project / name)
    return docker_dir


def test_root_dependency_inputs_and_dockerfile_copy_are_consistent() -> None:
    for name in REQUIRED_COPY_INPUTS:
        path = PROJECT_ROOT / name
        assert path.is_file(), f"missing root Docker prerequisite: {name}"
        assert path.stat().st_size > 0, f"empty root Docker prerequisite: {name}"

    sources = _dependency_copy_sources(DOCKERFILE_PATH)
    assert set(sources) == set(REQUIRED_COPY_INPUTS)
    assert tuple(sources) == REQUIRED_COPY_INPUTS

    instructions = _dockerfile_instructions(DOCKERFILE_PATH)
    from_args = next(args for instruction, args in instructions if instruction == "FROM")
    base_image = next(arg for arg in from_args if not arg.startswith("--"))
    match = re.fullmatch(r"python:(\d+\.\d+)-slim", base_image)
    assert match is not None, base_image
    pins = [
        line.split("#", 1)[0].strip()
        for line in (PROJECT_ROOT / ".python-version").read_text(encoding="utf-8").splitlines()
        if line.split("#", 1)[0].strip()
    ]
    assert pins == [match.group(1)]


def test_materialized_compose_context_contains_every_copy_input(tmp_path: Path) -> None:
    service = _compose_service(COMPOSE_PATH)
    build = service["build"]
    assert isinstance(build, dict)
    assert build["context"] == "../../"
    assert build["dockerfile"] == "infrastructure/docker/Dockerfile"

    materialized_root = tmp_path / "project"
    materialized_docker = _materialize(materialized_root)
    materialized_compose = materialized_docker / "docker-compose.yml"
    materialized_service = _compose_service(materialized_compose)
    materialized_build = materialized_service["build"]
    assert isinstance(materialized_build, dict)

    compose_dir = materialized_compose.parent
    context = (compose_dir / str(materialized_build["context"])).resolve()
    assert context == materialized_root.resolve()
    dockerfile = (context / str(materialized_build["dockerfile"])).resolve()
    assert dockerfile == (materialized_docker / "Dockerfile").resolve()

    for source in _dependency_copy_sources(dockerfile):
        candidate = context / source
        assert candidate.is_file(), f"COPY input missing from build context: {source}"
        assert candidate.stat().st_size > 0

    volumes = materialized_service["volumes"]
    assert isinstance(volumes, list)
    host_mount = str(volumes[0]).split(":", 1)[0]
    assert (compose_dir / host_mount).resolve() == context


def test_reference_docs_explain_materialization_and_direct_build_gap() -> None:
    readme = README_PATH.read_text(encoding="utf-8")
    for expected in (
        "reference only",
        "Materialize before use",
        "_template_resources/infrastructure/docker",
        "infrastructure/docker",
        "pyproject.toml",
        "uv.lock",
        ".python-version",
        "COPY pyproject.toml uv.lock .python-version",
    ):
        assert expected in readme, f"Docker reference README omits {expected!r}"

    service = _compose_service(COMPOSE_PATH)
    build = service["build"]
    assert isinstance(build, dict)
    direct_context = (COMPOSE_PATH.parent / str(build["context"])).resolve()
    assert direct_context == (PROJECT_ROOT / "_template_resources").resolve()
    missing = {name for name in REQUIRED_COPY_INPUTS if not (direct_context / name).is_file()}
    assert missing == set(REQUIRED_COPY_INPUTS)
