# Verification record — Template SIA

## Local commands

```bash
python -m pytest -q
```

## Expectations

- Run the commands above on the exact commit under review.
- Record exact commands and results in PR descriptions and [CHANGELOG.md](../CHANGELOG.md).
- Keep documentation links valid and release metadata consistent across `pyproject.toml`/`package.json`, `CITATION.cff`, `CHANGELOG.md` and `codemeta.json`.

## Documentation gate

Run `python scripts/check_docs_links.py` to verify relative links in public authoring documentation. The CI workflow runs this check before installing test dependencies.

The manuscript config lists the placeholder-free `standard_record/` files alongside the authored token-injected render sections.

## Container reference

The vendored `_template_resources/infrastructure/docker/` assets are
reference-only. `docker-compose.yml` expects the canonical
`<project>/infrastructure/docker/` layout with root `pyproject.toml`,
`uv.lock`, and `.python-version` (pinned `3.14`). Materialize the directory
before invoking Compose, as documented in
[`_template_resources/infrastructure/docker/README.md`](../_template_resources/infrastructure/docker/README.md).
`tests/test_docker_reference_inputs.py` verifies the Dockerfile dependency
`COPY` inputs, root runtime pin and materialized Compose build context
offline; no container build or Docker daemon is exercised.

## Publication snapshot

In a prepared standalone checkout, use
`python scripts/z_generate_manuscript_variables.py --figure-sections-only`
to rebuild the figure-bearing pages from the saved run. The source links
remain relative to the authored chapters. Published pages under
`output/manuscript/` use `../figures/`.

The loop writes its own run manifest during analysis. The published snapshot
covers the stable files selected by the platform after rendering. Use
`python -m pytest -q tests/ledger/test_artifact_manifest.py tests/manuscript/test_reports.py tests/test_figures.py`
to check the actual file bytes and figure targets. Refresh the platform
snapshot after changing any registered output. The inventory excludes its
own manifest and the platform's evidence, statistics, validation and provenance
reports. The composition and test reports remain registered.

### Reproduce the validated snapshot

Use a clean, disposable checkout of
[Template 13bf006c](https://github.com/docxology/template/tree/13bf006c20ca3b92ad8e53d7d1d400789d45eb7e)
with its locked environment. Replace the exemplar in the disposable tree
with this repository's tracked files at `projects/templates/template_sia/`.
Keep `docs/manuscript/` in place. Leave out the nested Git directory.
The platform uses its own Git checkout to classify shippable outputs.

Run these commands at the prepared Template root with Python 3.15.
The retained fixture run provides the manuscript values.

```sh
export PYTHONPATH="$PWD"
python projects/templates/template_sia/scripts/z_generate_manuscript_variables.py --figure-sections-only
python scripts/pipeline/stage_03_render.py --project templates/template_sia --skip-manuscript-hydration
python scripts/pipeline/stage_04_validate.py --project templates/template_sia
python - <<'PY'
from pathlib import Path
from infrastructure.core.pipeline.artifacts import collect_stable_output_inventory
from infrastructure.reporting.output_statistics import collect_output_statistics, write_output_statistics_reports
from infrastructure.validation.publication.rendered_provenance import validate_current_rendered_provenance

root = Path.cwd().resolve()
name = "templates/template_sia"
project = root / "projects" / name
out = project / "output"
files = collect_stable_output_inventory(out)
assert not files.issues and files.mode == "stable-shippable-output-v1"
stats = collect_output_statistics(root, name, project_dir=project, inventory=files, enabled_formats={"pdf", "html"})
assert stats["total_files"] == len(files.files)
write_output_statistics_reports(out, stats)
result = validate_current_rendered_provenance(root, name)
assert result.valid, result.issues
PY
```

Review the stable files and seven control reports together before copying
them back. Keep the generated web font resource with its HTML pages.
Run the repository tests in a clean checkout after staging the full set.
The validation report binds the manifest. The provenance receipt binds
both records to the same manuscript, configuration and output files.
