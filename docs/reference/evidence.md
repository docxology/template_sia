# Fixture replay evidence

The [claim ledger](../../data/claim_ledger.yaml) records the expected values
and evidence for the manuscript's claims. Use the saved run summary and
per-generation results to inspect the recorded scores for the
[synthetic threshold task](mini_classify.md).

From the Template runner after following the
[fixture replay quickstart](../quickstart.md#verify-and-render), read the
shipped run's JSON reports. The quickstart sets `project` to the disposable
checkout. Use the run directory selected by the
[project configuration](../manuscript/config.yaml).

```bash
uv run --offline --no-sync --python 3.14 python - "$project/output/runs/run_1" <<'PY'
import json
import sys
from pathlib import Path

run_dir = Path(sys.argv[1])
summary = json.loads((run_dir / "run_summary.json").read_text(encoding="utf-8"))
generations = summary["generations"]
if (
    summary["execution_mode"] != "fixture_replay"
    or summary["live"] is not False
    or summary["feedback_policy"]["live_mutation_enabled"] is not False
    or not generations
    or any(row["source_mode"] != "fixture_replay" for row in generations)
):
    raise SystemExit("Expected a completed fixture replay summary.")

for row in generations:
    generation = int(row["generation"])
    path = run_dir / f"gen_{generation}" / "results.json"
    result = json.loads(path.read_text(encoding="utf-8"))
    metric = f"{result['metric_name']}={result['metric_value']}"
    print(f"generation {generation} {metric} samples={result['n_samples']}")
PY
```

The command reads only the saved summary and score files. A fixture summary carries
per-generation feedback flags. The run-level
`feedback_policy.live_mutation_enabled` field identifies the execution policy.
Use the scores as evidence of repeatable evaluation on the synthetic samples.
The [output inventory](../output_conventions.md) locates the Stage 04
validation report and provenance receipt.
