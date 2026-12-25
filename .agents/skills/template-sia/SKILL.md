---
name: template-sia
description: SIA (Self-Improvement Agent) harness exemplar — Meta/Target/Feedback loops, public/private splits, fixture replay, fail-closed validation.
version: 0.1.0
author: docxology
license: MIT
tags: [exemplar, sia, self-improvement, harness]
---

# template-sia

Project-scoped skill for this standalone exemplar. Load it when working inside
the project root.

## When to Use

- Working inside the `template_sia` exemplar — running scripts, editing source,
  or regenerating outputs.
- Forking this exemplar as the starting scaffold for a new research project.
- Validating that the exemplar's contracts (thin-orchestrator, layer boundaries,
  no-mocks testing) still hold after changes.

## Quick Reference

From this repository's project root:

```bash
.venv/bin/python -m pytest tests/ --cov=src/template_sia --cov-fail-under=90 -m "not requires_ollama"
.venv/bin/python scripts/run_sia_loop.py
.venv/bin/python scripts/z_generate_manuscript_variables.py
```

Monorepo-only stages require a `docxology/template` checkout:

```bash
# From the docxology/template root
uv run python scripts/pipeline/stage_02_analysis.py --project templates/template_sia
uv run python scripts/pipeline/stage_03_render.py --project templates/template_sia
uv run python scripts/pipeline/stage_04_validate.py --project templates/template_sia
uv run python scripts/pipeline/stage_05_copy.py --project templates/template_sia
```

## Pitfalls

- **Keep scripts thin.** Business logic belongs in `src/` or shared
  `infrastructure/`, not in `scripts/`. `src/template_sia/loop/loop.py` owns the project adapter;
  `scripts/run_sia_loop.py` only parses flags and presents result paths.
- **No mocks.** All tests must use real data, real files, and real
  computation.
- **Outputs are disposable.** Never hand-edit `output/` — regenerate from
  source and config.
- **Run from the project root.** The quick-reference commands assume this
  repository root as working directory.

## Cross-refs

- Project contract: [`AGENTS.md`](../../../AGENTS.md)
- README: [`README.md`](../../../README.md)
- TODO: [`TODO.md`](../../../TODO.md)
