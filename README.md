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

## Layout

```text
benchmark/tasks.yaml       25-task registry and evaluation contracts
benchmark/task_schema.yaml Human-readable schema reference
configs/mvp.yaml           Runtime and data-location defaults
docs/MVP.md                Scope, assumptions, and acceptance criteria
src/metagentbench/         Initial package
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

## Status

Scaffold initialized on 2026-12-07. Dataset selection, task-specific reference artifacts, agent implementations, and experimental results are pending.
