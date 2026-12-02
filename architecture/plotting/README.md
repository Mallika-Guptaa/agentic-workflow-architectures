# Plot average errors against workflow difficulty

This produces the requested six-line chart: B1, B2, B3, B4, B5 and P.

- X: Level 1 Linear, Level 2 DAG, Level 3 Cyclic. These are structural categories, not empirically calibrated difficulty scores.
- Y: average number of failed independent output checks per final workflow (0–3 for the supplied scorer). This counts failed test inputs, not unique source-code defects or accumulated internal error messages.
- Repeats are averaged within each workflow, then workflows are weighted equally. Shading is a seeded 95% percentile bootstrap over workflow units. With only one workflow there is no interval; very small samples cannot support general claims.

## Generate the included demonstration

Install matplotlib (`python -m pip install matplotlib`) or the included scientific dependency lock. From the project root:

```sh
python plotting/make_demo.py
python plotting/plot_errors.py --input evidence/plot-demo/scores.csv --output plots/offline-demo
```

No model or API key is needed for this example. It executes 36 explicitly scripted runs: six architectures × two domains × three structures, all with a unit fault. Every scripted agent first returns the bad candidate, then the canonical repair if asked. This policy is chosen solely to exercise plotting; it is not a measure of architecture or LLM effectiveness. Coincident curves overlap; the CSV preserves all six series. An example PNG/SVG/PDF and numeric summaries are included under `plots/offline-demo/`.

## Plot real experiment results

Prepare a manifest selecting one matched experiment cohort. Example shape (replace with actual report paths and all required runs):

```json
{
  "cohort": "model-settings-dataset-split-memory-policy-v1",
  "run_kind": "live_llm",
  "runs": [
    {"report": "runs/ACTUAL_RUN_ID.json", "case_id": "climate_linear__units", "repeat": 0}
  ]
}
```

Paths are relative to the manifest. Include every architecture for every case/repeat at each of the three levels. B1 does not call an LLM but belongs to the same live-experiment cohort. Then:

```sh
python plotting/export_scores.py --manifest experiments/manifest.json --output experiments/scores.csv
python plotting/plot_errors.py --input experiments/scores.csv --output plots/experiment
```

The exporter evaluates each final candidate on a fixed, common three-input suite using the independent oracle. It runs after experiments and does not return scores to agents. An execution failure counts once for that input. It verifies candidate hashes and rejects reports mislabeled as live/scripted. The supplied probe inputs are already part of this pilot's development testing; **they are not a fresh held-out dataset**. A publication experiment needs separately frozen held-out cases and an independent scorer appropriate to its scientific tasks. This score evaluates output correctness; structural adherence should be reported separately.

For another evaluator, supply CSV columns:

`run_id,architecture,difficulty,case_id,repeat,cohort,run_kind,errors,checks`

Errors/checks/repeat must be nonnegative integer counts with checks > 0 and errors ≤ checks. Difficulty is `linear`, `dag` or `cyclic`; run_kind is `live_llm` or `offline_scripted`. The plotter rejects missing architectures, unmatched cases, duplicate case/repeat records, mixed cohorts, mixed live/scripted rows and unequal check counts. It does not silently fill missing cells with zero. Users must ensure cohort labels really correspond to matched model/version, prompts, budgets, data split, backend and memory settings; the label itself is not proof.

Outputs: `errors_by_difficulty.png`, `.svg`, `.pdf`, `summary.csv`, and `plot_metadata.json`. PNG is convenient for viewing; SVG/PDF retain vector quality. No live six-architecture comparison exists yet, so the included graph is prominently labeled as an offline scripted demonstration.
