# MetAgentBench

MetAgentBench is a research benchmark for evaluating multi-agent systems that analyze satellite meteorological data. The initial target is an IEEE SPACE 2027 study focused on a reproducible framework spanning dataset discovery, preprocessing, data fusion, scientific analysis, and scientific verification.

## MVP

The MVP is a task registry and execution contract, not a completed scientific dataset. It provides:

- 25 benchmark task specifications across five capability families.
- A common input/output/evidence schema for agent runs.
- Explicit separation between task prompts, reference artifacts, and evaluation metrics.
- A lightweight Python package for loading and validating task definitions.
- Configuration placeholders for local, cloud, or hybrid execution.

No benchmark ground truth or experiment result is included yet. Reference artifacts must be produced and reviewed from authoritative data sources before scoring.

The current study profile points to the external INSAT and GPM data at `D:/Projects/@GeoVision/Insat_data` and `D:/Projects/@GeoVision/PyGeoParallax-IN/datasets`. See [docs/DATASET_PROFILE.md](docs/DATASET_PROFILE.md) and [configs/datasets.yaml](configs/datasets.yaml); the data stays outside Git.

## Layout

```text
benchmark/tasks.yaml       25-task registry and evaluation contracts
benchmark/task_schema.yaml Human-readable schema reference
benchmark/pilot_instances.yaml  Five concrete pilot task instances
benchmark/study_instances.yaml  All 25 concrete study task instances
configs/mvp.yaml           Runtime and data-location defaults
configs/datasets.yaml      External study dataset profile
configs/experiment_protocol.yaml  Controlled comparison design
configs/agent_runtime.yaml  Provider-neutral model runtime settings
data/catalog/              Generated inventory and leakage reports
docs/MVP.md                Scope, assumptions, and acceptance criteria
docs/DATASET_PROFILE.md   Dataset roles and reproducibility rules
docs/PILOT.md              Pilot execution order and acceptance gate
docs/EXPERIMENT_PROTOCOL.md  Experiment arms, metrics, and controls
docs/PROJECT_GUIDE.md  Comprehensive project report and technical guide
src/metagentbench/         Initial package
scripts/audit_datasets.py  Dataset catalog and split audit
scripts/audit_geographic_leakage.py  Geographic, orbital, and temporal near-duplicate leakage audit
scripts/validate_study_inputs.py  Input schema and manifest validation
scripts/validate_replay_provenance.py  Run provenance and replayability validation
scripts/verify_paired_representations.py  x_A versus x_B normalization and pixel-equivalence verification
scripts/audit_labels.py      Label, mask, and patch-quality audit
scripts/run_majority_baseline.py  Deterministic label-only baseline
scripts/run_input_baselines.py  Deterministic x_A versus x_B baseline
scripts/run_split_sensitivity_baselines.py  Option A >72h split-boundary sensitivity baselines
scripts/run_pilot_checks.py     Pilot manifest and automated checks
scripts/run_pilot_evaluator.py  Task-specific pilot checks
scripts/run_study_evaluator.py  Task-specific 25-task study candidate checks and review gate
scripts/run_pilot_agents.py     Deterministic multi-agent pilot coordinator
scripts/run_single_agent_pilot.py  Deterministic single-agent comparison stub
scripts/run_controlled_pilot_comparison.py  Evidence-only single/multi-agent comparison and scoring
scripts/run_model_backed_comparison.py  Model-backed single/multi-agent pilot comparison
scripts/score_model_backed_comparison.py  Workflow-quality scoring and descriptive comparison report
docs/MODEL_BACKED_COMPARISON_REPORT.md  Descriptive arm-level pilot comparison report

Project continuation: see [docs/HANDOVER.md](docs/HANDOVER.md) for the current state, approved runs, commands, and remaining tasks.
scripts/run_ollama_smoke_test.py   One-request local model smoke test
scripts/run_real_single_agent.py  First real qwen3:8b pilot task
scripts/run_real_single_agent_pilot.py  Real qwen3:8b five-task pilot
scripts/check_review_gate.py    Human-review promotion gate
scripts/build_review_packet.py  Human-review packet generator
scripts/build_study_review_packet.py  25-task study human-review packet generator
scripts/run_study_comparison.py  Gated 25-task study comparison runner
scripts/score_study_comparison.py  Gated 25-task study scoring and inferential evaluator
docs/STUDY_COMPARISON_REPORT.md  Official 25-task study comparison report (with bootstrap & Holm-Bonferroni)
docs/SCIENTIFIC_INTERPRETATION.md  Scientific interpretation, anomaly forensics, and limitation review
docs/REPRODUCIBILITY.md    IEEE SPACE 2027 reproducibility package and verification commands
scripts/build_paper_artifacts.py  Reproducible CSV/LaTeX table and PDF/PNG figure generator
paper/                     IEEEtran manuscript (`main.tex`, `main.pdf`), tables, and figures
tests/                     Contract tests
```

## Quick start

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
pytest
```

The current tests validate the registry contract only; they do not run an agent or claim scientific performance.

To refresh the local dataset audit:

```powershell
py scripts/audit_datasets.py
py scripts/validate_study_inputs.py
py scripts/audit_labels.py
py scripts/run_majority_baseline.py
py scripts/run_input_baselines.py

# Evidence-only pilot comparison; not a scientific performance experiment
py scripts/run_controlled_pilot_comparison.py
```

## Status

Scaffold initialized on 2026-12-07. Dataset selection, task-specific reference artifacts, agent implementations, and experimental results are pending.
