# Agent instructions — template_sia

Read this file before modifying any file in this project.

## Seven rules

1. **Layer boundaries.** Harness logic belongs in `infrastructure/sia/` (Layer 1) or `src/` (Layer 2). Scripts under `scripts/` coordinate only — no generation state machines in scripts.

2. **Deterministic default.** Default pipeline runs use `live=False` fixture replay from `src/template_sia/fixtures/recorded_generations/`. CI may exercise controlled loopback transport and real Docker numeric mutations with an explicitly provisioned pinned image; default tests never call an actual model or paid provider. Missing preconditions provide no live acceptance.

3. **Task layout contract.** Every task under `tasks/<name>/` must expose `data/public/`, `data/private/`, `reference/`, and a public `evaluate.py` that writes `results.json` with keys `metric_name`, `metric_value`, `n_samples`.

4. **No mocks.** Tests use real temp directories, real CSV fixtures, real subprocess calls to `evaluate.py`, and real JSON artifacts. Never import `unittest.mock`, `MagicMock`, or `@patch`.

5. **Coverage gate.** `src/template_sia/` must stay ≥ 90% line+branch. The live
   percentage is tracked in the monorepo's `docs/_generated/COUNTS.md`.

6. **Manuscript tokens.** Numeric results in prose use `{{SIA_*}}` placeholders hydrated by `scripts/z_generate_manuscript_variables.py` after analysis — never hard-code generation metrics in committed manuscript sources.

7. **Scope.** This exemplar demonstrates the harness contract inspired by [arXiv:2605.27276](https://arxiv.org/abs/2605.27276). Do not vendor upstream `hexo-ai/sia` code or claim benchmark SOTA without live runs.

## Verification checklist

Before submitting changes, run from the standalone project root:

```bash
.venv/bin/python -m pytest tests/ --cov=src/template_sia --cov-fail-under=90 -m "not requires_ollama"
.venv/bin/python -m infrastructure.sia.cli validate tasks/mini_classify
```

Monorepo-only drift validation (requires a `docxology/template` checkout):

```bash
uv run python scripts/audit/check_template_drift.py --strict --project templates/template_sia
```
