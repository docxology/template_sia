# src/ — template_sia

| Module | Role |
| --- | --- |
| `template_sia/loop/loop.py` | Layer-2 adapter: project config/fixtures → `infrastructure.sia.run_sia_loop` → reports, variables, figures, and manifest |
| `template_sia/loop/loop_config.py` | Reads the canonical `project_config.sia` from `manuscript/config.yaml` or `docs/manuscript/config.yaml` |
| `template_sia/loop/approval.py` | Typed `ApprovalContract`: fail-closed sandbox/diff/rollback/owner-receipt validation for `live_proposal`/`live_apply` forks (`fixture_replay` requires none of it) |
| `template_sia/manuscript/reports.py` | Loop markdown + manuscript variable hydration |
| `template_sia/ledger/artifact_manifest.py` | Artifact manifest writer (hashes + metadata) for SIA loop outputs |
| `template_sia/ledger/generation_records.py` | Loads SIA generation records from disk |
| `template_sia/manuscript/manuscript_tokens_core.py` | Core `{{TOKEN}}` values for template_sia's manuscript |
| `template_sia/manuscript/manuscript_tokens_metrics.py` | Metric-table tokens derived from `run_summary.json` |
| `template_sia/manuscript/manuscript_variables.py` | Render-time manuscript variables (composes the token modules above) |
| `template_sia/loop/reference_agent.py` | `feature_0`-threshold target agent mirroring `tasks/mini_classify/reference/reference_target_agent.py`, plus a standalone `majority_label` helper (unit-tested, not invoked by the loop) |
| `template_sia/figures/` | Figure subpackage (`figure_registry.py` + SIA loop/heatmap/improvement-delta/metrics figures) — see its own [`AGENTS.md`](template_sia/figures/AGENTS.md) |
| `template_sia/fixtures/` | Recorded generation payloads for deterministic CI |

Scripts under `../scripts/` must import from here — no business logic or
compatibility implementation lives in scripts.
