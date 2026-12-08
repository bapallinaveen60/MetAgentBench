# Reproducibility Package (IEEE SPACE 2027)

This guide specifies the exact pinned configuration, read-only external data requirements, verification commands, and artifact generation pipeline backing the MetAgentBench IEEE SPACE 2027 study (`study-comparison-20261208T115713Z`).

---

## 1. Environment & Pinned Parameters

- **Language & test runtime:** Python 3.11+ with `pyyaml`, `numpy`, `matplotlib`, `pytest` (`pip install -e ".[dev]"`).
- **Optional LaTeX build:** MiKTeX / TeX Live with `IEEEtran.cls`, `booktabs`, `graphicx`, `amsmath`, `url` (`pdflatex`).
- **Model runtime ([configs/agent_runtime.yaml](../configs/agent_runtime.yaml)):**
  - Provider/model: `ollama:qwen3:8b` (`http://localhost:11434`)
  - Caps & controls: `max_requests: 5` (`1` for `single_agent`, `<= 5` for `multi_agent`), `max_tokens: 384`, `timeout_seconds: 300`, `allow_external_network: false`, `max_parallel_tasks: 1`
- **Statistical settings ([configs/experiment_protocol.yaml](../configs/experiment_protocol.yaml)):**
  - Paired nonparametric bootstrap over `25` task instances (`1,000` resamples, 95% percentile CI, seed `42`)
  - Holm-Bonferroni correction across the 5 primary workflow metrics (`alpha: 0.05`)

---

## 2. External Read-Only Datasets

External data stays outside Git (paths declared in [configs/datasets.yaml](../configs/datasets.yaml)):

- `D:\Projects\@GeoVision\Insat_data` (`train.npz` `5,082` patches, `test.npz` `2,197` patches, `manifest.csv`, `Benchmark/` `182` INSAT-3D/3DR HDF5 files)
- `D:\Projects\@GeoVision\PyGeoParallax-IN\datasets` (`60` files including GPM Ku-band HDF5 products)

> **Safeguard:** Large `.npz` and `.h5`/`.hdf5` files remain untouched (`metadata_inventory_only` / deferred checksums). `-99` is the declared ignored mask, `x_A` and `x_B` are paired inputs, and `ground_truth_status` remains `pending`.

---

## 3. End-to-End Verification & Regeneration Commands

Run from repository root (`D:\Projects\@GeoVision\MetAgentBench`):

### A. Contract & Unit Test Suite (No External Model Needed)
```powershell
py -m pytest -q
```
Expected result: all contract, audit, provenance, scoring, statistical, and paper-artifact tests pass (`53 passed`).

### B. Refresh Deterministic Dataset, Label, Leakage, & Baseline Audits
*(Requires read-only access to the external dataset directories listed in Section 2.)*
```powershell
py scripts/audit_datasets.py
py scripts/validate_study_inputs.py
py scripts/audit_labels.py
py scripts/verify_paired_representations.py
py scripts/audit_geographic_leakage.py
py scripts/run_majority_baseline.py
py scripts/run_input_baselines.py
py scripts/run_split_sensitivity_baselines.py
```

### C. Regenerate Human-Review Gate & Re-Score Approved 25-Task Run
```powershell
py scripts/run_study_evaluator.py
py scripts/score_study_comparison.py --run-dir data/runs/study-comparison-20261208T115713Z
py scripts/validate_replay_provenance.py --run-dir data/runs/study-comparison-20261208T115713Z
```

### D. Optional Re-Execution of Live Model-Backed 25-Task Study
*(Requires local Ollama running `qwen3:8b`; outputs are written to `data/runs/`.)*
```powershell
py scripts/run_study_comparison.py --resume-latest
```

### E. Regenerate Paper Tables, Figures, and PDF Manuscript
```powershell
py scripts/build_paper_artifacts.py
Set-Location paper
pdflatex -interaction=nonstopmode main.tex
pdflatex -interaction=nonstopmode main.tex
Set-Location ..
```

---

## 4. Mapping Manuscript Claims to Source Artifacts

| Paper Asset | Backing Source JSON / Module |
| --- | --- |
| Table 1 (`table1_study_workflow_inferential.*`) | [data/catalog/study_comparison_report.json](../data/catalog/study_comparison_report.json) |
| Table 2 (`table2_family_breakdown.*`) & Fig. 2 | [data/catalog/study_comparison_report.json](../data/catalog/study_comparison_report.json) via [src/metagentbench/paper_artifacts.py](../src/metagentbench/paper_artifacts.py) |
| Table 3 (`table3_pilot_vs_study_ablation.*`) & Fig. 3(b) | [data/catalog/model_backed_comparison_report.json](../data/catalog/model_backed_comparison_report.json), [data/catalog/replay_provenance_audit.json](../data/catalog/replay_provenance_audit.json), [data/catalog/study_comparison_report.json](../data/catalog/study_comparison_report.json) |
| Table 4 (`table4_domain_baselines_sensitivity.*`) | [data/catalog/split_sensitivity_baseline.json](../data/catalog/split_sensitivity_baseline.json) |
| Dataset & leakage numbers | [data/catalog/label_audit.json](../data/catalog/label_audit.json), [data/catalog/paired_representation_audit.json](../data/catalog/paired_representation_audit.json), [data/catalog/geographic_leakage_audit.json](../data/catalog/geographic_leakage_audit.json) |
| Forensic interpretation & anomaly analysis | [docs/SCIENTIFIC_INTERPRETATION.md](SCIENTIFIC_INTERPRETATION.md) |
