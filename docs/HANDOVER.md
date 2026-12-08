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
10. The initial model-backed five-task comparison (`model-backed-comparison-20261207T172837Z`) was run with `qwen3:8b` and human-approved.
11. Calibrated workflow-quality scoring (`src/metagentbench/scoring.py`) and descriptive comparison reports (`data/catalog/model_backed_comparison_report.json`, `docs/MODEL_BACKED_COMPARISON_REPORT.md`) were implemented via `scripts/score_model_backed_comparison.py`.
12. Coordinator synthesis and verifier handoff (`specialist(s) -> coordinator -> verifier`, within 1 request per role) were added to `run_model_coordinated_instance` in `src/metagentbench/agents.py`.
13. The updated five-task comparison (`model-backed-comparison-20261207T180616Z`) was run with `qwen3:8b` (`timeout_seconds: 300`), human-approved for scoring, and scored into the updated comparison report.
14. Deterministic geographic near-duplicate leakage audit (`scripts/audit_geographic_leakage.py` -> `data/catalog/geographic_leakage_audit.json`) and `x_A`/`x_B` transformation & pixel-equivalence audit (`scripts/verify_paired_representations.py` -> `data/catalog/paired_representation_audit.json`) were implemented and run.
   - Geographic/temporal scope observed: train `2018-06-01T00:45:00Z..2023-08-31T04:45:00Z` (823 scenes), test `2023-09-01T03:45:00Z..2024-09-30T09:15:00Z` (347 scenes), domain `lat=[7.5043, 36.9975]`, `lon=[68.0105, 95.5733]`.
   - Leakage finding: 0 exact scene/patch/GPM-orbit/calendar-day overlaps, but 11 scene pairs within 72h (min gap `23.0h`) and 17 exact-tile (`0.0 km`) spatiotemporal pairs within `57.5h..71.0h` across the Aug 29–Sep 3, 2023 split transition (`status: near_duplicate_or_split_leakage_detected` — requires split-boundary decision before the 25-task study).
   - Paired `x_A`/`x_B` verification: `valid: true`; 0 NaNs/Infs; `[0.0, 1.0]` bounded `float16`; exact `0.0` error against source `BT_patches`/`corrected` normalization (`50+50` sampled) and exact `manifest.csv` valid-label reconciliation (`27,066,502` train / `12,277,933` test); `57.8%` (`train`) / `58.0%` (`test`) pixel equality and `~1.7 K` overall MAE (`0.0114` / `0.0113` normalized).
15. Replayability and provenance validation (`src/metagentbench/provenance.py`, `scripts/validate_replay_provenance.py` -> `data/catalog/replay_provenance_audit.json`) was added and wired into `run_model_single_agent_instance` / `run_model_coordinated_instance` via `run_manifest.json` (with `prompt_sha256`, `input_inventory`, and `runtime_config`).
16. Geographic scope, temporal windows, verified `x_A`/`x_B` status, and the Aug 29–Sep 3, 2023 split-boundary note were recorded in `configs/datasets.yaml`, `configs/experiment_protocol.yaml`, and `docs/DATASET_PROFILE.md`.
17. Structured deliverable (`required_artifacts` -> `artifacts/<name>.json`) and structured `assumptions` parsing/materialization (`parse_structured_response`) were implemented in `src/metagentbench/agents.py`, with role-vs-deliverable separation in `src/metagentbench/scoring.py` and `src/metagentbench/provenance.py`.
18. Split-boundary sensitivity summary (`docs/SPLIT_BOUNDARY_REVIEW.md`), full 25-task concrete contracts (`benchmark/study_instances.yaml`), 25-task `ROLE_BY_TASK` and `CHECKERS` coverage, 25 candidate reference artifacts with pending review gates (`data/catalog/study_reference/` via `scripts/run_study_evaluator.py`), and the gated paired bootstrap + Holm-Bonferroni statistics module (`src/metagentbench/stats.py`) were added.
19. Option A (`>72h` split-boundary sensitivity filter) was approved by the user and implemented via `buffered_test_mask` (`src/metagentbench/audits.py`) and `scripts/run_split_sensitivity_baselines.py` (`data/catalog/split_sensitivity_baseline.json`), retaining `2,159` of `2,197` test patches (`38` patches / `5` Sep 1–3, 2023 scenes excluded in the buffered sensitivity check without modifying external files).
20. The 25-task human-review packet (`scripts/build_study_review_packet.py` -> `docs/STUDY_REVIEW_PACKET.md`) and gated 25-task runner/scorer (`scripts/run_study_comparison.py`, `scripts/score_study_comparison.py`) were added.
21. All 25 candidate study reference records in `data/catalog/study_reference/reviews/` were inspected and human-approved (`review_gate.json` status: `approved_for_reference_promotion`, `25/25`), unlocking `scripts/run_study_comparison.py`.
22. The full 25-task controlled comparison (`study-comparison-20261208T115713Z`, `50` rows: `25` single-agent + `88` multi-agent requests) was completed with `qwen3:8b`, human-approved (`data/catalog/model_review/study-comparison-20261208T115713Z.json`), and scored with `scripts/score_study_comparison.py` (`50/50` provenance-valid and fully replayable; paired bootstrap + Holm-Bonferroni reports written to `data/catalog/study_comparison_report.json` and `docs/STUDY_COMPARISON_REPORT.md`).
23. Completed scientific interpretation, root-cause anomaly diagnostics (`STUDY-SV-03` lexicalization artifact, `STUDY-SA-02` citation omissions, `3.96x` token overhead vs. contract-engineering gains), Option A split-sensitivity synthesis, and threats-to-validity review in `docs/SCIENTIFIC_INTERPRETATION.md`.
24. Built the IEEE SPACE 2027 manuscript and reproducibility package: `src/metagentbench/paper_artifacts.py` + `scripts/build_paper_artifacts.py` generating `paper/tables/` (4 CSV + 4 LaTeX tables) and `paper/figures/` (3 PDF/PNG figures), compiled `paper/main.tex` -> `paper/main.pdf` (6 pages via `pdflatex`), and documented exact verification steps in `docs/REPRODUCIBILITY.md`.

## Latest model-backed run

Run directory:

`D:\Projects\@GeoVision\MetAgentBench\data\runs\study-comparison-20261208T115713Z`

Summary:

- 25 single-agent task outputs (`25` requests; `26,126` prompt tokens, `3,194` generated tokens, `29,320` total)
- 25 multi-agent task outputs with specialist -> coordinator synthesis -> verifier handoff (`88` requests; `107,754` prompt tokens, `8,279` generated tokens, `116,033` total)
- `50/50` rows provenance-valid and fully replayable (`run_manifest.json` + SHA-256 checks); `0` hits to `384`-token cap; `claims: []`, `339` structured assumptions
- Inferential summary: `0/5` primary workflow metrics statistically significant after Holm-Bonferroni correction (`alpha = 0.05`, `1,000` bootstrap resamples, seed `42`)
- Status: `study_comparison_inferential_workflow_metrics_no_scientific_claims` (`ground_truth_status: pending`)
- Review: approved for scoring by the user (`data/catalog/model_review/study-comparison-20261208T115713Z.json`)

Approval record:

[data/catalog/model_review/study-comparison-20261208T115713Z.json](../data/catalog/model_review/study-comparison-20261208T115713Z.json)

Comparison & interpretation reports:

- [data/catalog/study_comparison_report.json](../data/catalog/study_comparison_report.json)
- [docs/STUDY_COMPARISON_REPORT.md](../docs/STUDY_COMPARISON_REPORT.md)
- [docs/SCIENTIFIC_INTERPRETATION.md](../docs/SCIENTIFIC_INTERPRETATION.md)
- Prior 5-task pilot report: [docs/MODEL_BACKED_COMPARISON_REPORT.md](../docs/MODEL_BACKED_COMPARISON_REPORT.md) (`model-backed-comparison-20261207T180616Z`)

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

Latest result: `53 passed`.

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

1. Optional: run a quick `qwen3:8b` pilot verification (or proceed after benchmark completion) to confirm `qwen3:8b` emits valid JSON `deliverables` and `assumptions` within `max_tokens: 384`.

### Benchmark completion

4. Benchmark completion gates (`25/25` reference reviews in `data/catalog/study_reference/review_gate.json` and Option A split-boundary review in `docs/SPLIT_BOUNDARY_REVIEW.md`) are approved. Proceed to Final study.

### Final study

9. Completed: 25-task controlled comparison (`study-comparison-20261208T115713Z`) and statistical evaluation (`docs/STUDY_COMPARISON_REPORT.md`).
10. Completed: Scientific interpretation and limitation review (`docs/SCIENTIFIC_INTERPRETATION.md`).
11. Completed: IEEE SPACE 2027 paper, tables, figures, and reproducibility package (`paper/main.tex`, `paper/main.pdf`, `paper/tables/`, `paper/figures/`, `docs/REPRODUCIBILITY.md`).

All Final study roadmap items (`1–11`) are now complete. Follow-on `v0.2` ideas (broadened limitation lexicons, sandboxed executable analysis checks, verifier-retry loops, and multi-model ablations) are documented in `docs/SCIENTIFIC_INTERPRETATION.md` Section 5.2.

## Recommended first action for the next AI

Start by reading this document, then inspect:

- `configs/experiment_protocol.yaml`
- `docs/EXPERIMENT_PROTOCOL.md`
- `scripts/run_model_backed_comparison.py`
- `src/metagentbench/agents.py`
- `src/metagentbench/scoring.py`
- `data/runs/model-backed-comparison-20261207T172837Z/comparison_summary.json`

Then implement the scoring/reporting task, run `py -m pytest -q`, and preserve the no-scientific-claims policy.
