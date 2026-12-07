# MetAgentBench handover

Last updated: 2026-12-07

## Project

Repository: `https://github.com/bapallinaveen60/MetAgentBench.git`

Local project directory: `D:\Projects\@GeoVision\MetAgentBench`

Research target: IEEE SPACE 2027 study on multi-agent analysis of satellite meteorological data, using INSAT/GPM-related data from:

- `D:\Projects\@GeoVision\Insat_data`
- `D:\Projects\@GeoVision\PyGeoParallax-IN\datasets`

The benchmark contains 25 planned tasks across dataset discovery, preprocessing, data fusion, scientific analysis, and scientific verification. Five tasks are used as the executable pilot.

## Current Git state

Current branch: `main`

Latest commit: `03c57ff Record model-backed comparison approval`

Previous important commits:

- `b591cb2 Implement model-backed agent comparison arms`
- `c1421cf Add controlled pilot comparison scoring`
- `50d2185 Approve corrected single-agent pilot outputs`
- `ed5f7bb Run real qwen3 single-agent pilot`

The working tree was clean after the latest commit.

## Local model

Ollama is installed and `qwen3:8b` is available:

```powershell
ollama list
ollama ps
```

Runtime configuration: [configs/agent_runtime.yaml](../configs/agent_runtime.yaml)

- Provider: Ollama
- Model: `qwen3:8b`
- Endpoint: `http://localhost:11434`
- Network access: disabled by project policy
- Maximum output tokens: 384
- Runtime request ceiling: 5; single-agent uses 1 request/task and multi-agent uses at most one request/role

## Completed work

1. Repository scaffold, task schema, 25-task registry, pilot registry, dataset profile, and experiment protocol were created.
2. External INSAT and PyGeoParallax-IN data paths were inventoried without copying or modifying the datasets.
3. Deterministic audits and baselines were created:
   - label-majority baseline
   - nearest-centroid `x_A` baseline
   - nearest-centroid `x_B` baseline
   - input validation and leakage checks
   - label audit and dataset audit
4. Five pilot reference artifacts were generated and human-approved:
   - `PILOT-DD-01`
   - `PILOT-PP-02`
   - `PILOT-DF-01`
   - `PILOT-SA-02`
   - `PILOT-SV-03`
5. The single-agent evidence context was improved and the five real local-model tasks were rerun.
6. The corrected single-agent pilot was reviewed and approved.
7. Controlled comparison protocol decisions were recorded:
   - paired nonparametric bootstrap, 1,000 resamples, percentile 95% interval, seed 42
   - Holm-Bonferroni correction at alpha 0.05 for primary workflow metrics
   - sequential execution and explicit local-model request budgets
8. Diagnostic comparison runner and workflow scoring layer were added.
9. Model-backed single-agent and multi-agent execution arms were implemented with preserved artifacts and traces.
10. The model-backed five-task comparison was run with `qwen3:8b` and human-approved.

## Latest model-backed run

Run directory:

`D:\Projects\@GeoVision\MetAgentBench\data\runs\model-backed-comparison-20261207T172837Z`

Summary:

- 5 single-agent task outputs
- 5 multi-agent task outputs
- Multi-agent role artifacts for every task
- All traces preserved
- Total usage: 9,695 prompt tokens and 4,143 generated tokens
- Status: `model_backed_pilot_pending_human_review_no_scientific_claims`
- Review: approved for scoring by the user

Approval record:

[data/catalog/model_review/model-backed-comparison-20261207T172837Z.json](../data/catalog/model_review/model-backed-comparison-20261207T172837Z.json)

The run was initially interrupted by an Ollama HTTP timeout on SV-03. The first four tasks were preserved, and SV-03 was completed successfully with a longer local timeout. The final `comparison_summary.json` includes all 10 rows.

## Important safety and interpretation rules

- Do not claim that the pilot demonstrates scientific performance or multi-agent superiority.
- Do not treat existing model-comparison JSON files as benchmark ground truth.
- Keep `ground_truth_status` pending until independently reviewed reference procedures exist.
- Treat `-99` as the declared ignored label; do not call its presence in both splits a leakage risk by itself.
- Treat `x_A` and `x_B` as paired input representations, not model outputs.
- Do not infer causality from descriptive baseline differences.
- Report deferred checksums for large files and metadata-only inventory for directories.
- Preserve failed runs and traces.
- Keep generated `data/runs/` outputs out of Git unless explicitly needed; they are ignored by the repository.

## Tests

Run from the repository root:

```powershell
py -m pytest -q
```

Latest result: `29 passed`.

## Useful commands

Run deterministic checks:

```powershell
py scripts/run_pilot_checks.py
py scripts/run_pilot_evaluator.py
py scripts/check_review_gate.py
```

Run deterministic evidence-only comparison:

```powershell
py scripts/run_controlled_pilot_comparison.py
```

Run model-backed comparison; this is expensive and can take several minutes:

```powershell
py scripts/run_model_backed_comparison.py
```

Run the real single-agent pilot with improved evidence context:

```powershell
py scripts/run_real_single_agent_pilot.py
```

## Remaining tasks

### Immediate

1. Score the approved model-backed outputs using workflow-quality metrics.
2. Inspect whether the multi-agent roles need coordinator synthesis and verifier handoff; the current implementation runs role calls sequentially but does not yet perform a final model synthesis step.
3. Produce a comparison report with descriptive arm-level metrics. Do not apply inferential claims to the five-task pilot.

### Benchmark completion

4. Create authoritative, independently reviewed reference artifacts for the remaining 20 tasks.
5. Complete geographic near-duplicate leakage review.
6. Independently verify paired `x_A`/`x_B` transformations and pixel equivalence.
7. Finalize geographic scope, temporal windows, and authoritative product procedures.
8. Add full replayability and provenance validation.

### Final study

9. Run the full 25-task controlled comparison only after references and review gates are complete.
10. Apply the recorded bootstrap and Holm-correction protocol.
11. Perform scientific interpretation and limitation review.
12. Prepare the IEEE SPACE 2027 paper, tables, figures, and reproducibility package.

## Recommended first action for the next AI

Start by reading this document, then inspect:

- `configs/experiment_protocol.yaml`
- `docs/EXPERIMENT_PROTOCOL.md`
- `scripts/run_model_backed_comparison.py`
- `src/metagentbench/agents.py`
- `src/metagentbench/scoring.py`
- `data/runs/model-backed-comparison-20261207T172837Z/comparison_summary.json`

Then implement the scoring/reporting task, run `py -m pytest -q`, and preserve the no-scientific-claims policy.
