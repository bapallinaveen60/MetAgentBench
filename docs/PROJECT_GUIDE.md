# MetAgentBench: Complete Project Report & Technical Guide

**Target venue:** IEEE SPACE 2027  
**Repository:** `https://github.com/bapallinaveen60/MetAgentBench.git`  
**Local workspace:** `D:\Projects\@GeoVision\MetAgentBench`  
**Last updated:** 2026-12-08  

---

## 1. Executive Summary & Research Objective

**MetAgentBench** is a reproducible benchmark framework designed to test a concrete scientific-workflow question ([configs/experiment_protocol.yaml](configs/experiment_protocol.yaml)):

> *"Can a multi-agent workflow analyze paired INSAT/GPM meteorological data with better evidence quality and reproducibility than simpler workflows?"*

Most agent benchmarks focus on single-turn code generation or unconstrained Q&A. In satellite meteorology, however, silent errors—such as mixing raw vs. packed precipitation codes, failing to exclude ignored pixels, leaking correlated storm scenes across train/test splits, or making unsupported causal claims—invalidate downstream science. MetAgentBench therefore evaluates **two orthogonal layers**:

1. **Deterministic reference baselines & data audits** over real INSAT-3DR and GPM precipitation datasets (establishing lower bounds, split integrity, and transformation equivalence).
2. **Agent workflow quality & provenance** comparing a **single-agent** baseline against a **role-coordinated multi-agent** pipeline (`specialist(s) -> coordinator synthesis -> verifier handoff`) under strict compute budgets, trace capture, and no-unreviewed-claims safeguards.

As of commit `38a14ae`, all deterministic dataset audits, the calibrated 5-task pilot comparison, Option A split-boundary governance, `25/25` candidate study reference approvals, `run_manifest.json` replayability validation, structured JSON deliverable extraction, and the gated inferential statistics module are complete and verified (`52 passed` unit/integration tests).

---

## 2. Repository Architecture

```text
MetAgentBench/
├── benchmark/
│   ├── task_schema.yaml          # Required fields for task specifications
│   ├── tasks.yaml                # 25 abstract task definitions (5 families x 5 tasks)
│   ├── pilot_instances.yaml      # 5 concrete pilot instances (1 per family)
│   └── study_instances.yaml      # All 25 concrete study instances grounded in real data
├── configs/
│   ├── mvp.yaml                  # Scaffold defaults
│   ├── datasets.yaml             # External data profile, label semantics, scope, split policy
│   ├── experiment_protocol.yaml  # Comparison arms, metrics, bootstrap/Holm & compute caps
│   └── agent_runtime.yaml        # Local Ollama config (qwen3:8b, max_tokens=384, timeout=300s)
├── src/metagentbench/
│   ├── registry.py               # Task YAML loader and validation
│   ├── data.py                   # Safe NPZ/HDF5/manifest inspection and identifier overlap
│   ├── labels.py                 # Label and patch-quality audit helpers
│   ├── baselines.py              # Global majority & nearest-centroid (x_A vs x_B) baselines
│   ├── audits.py                 # Geographic/temporal leakage, x_A/x_B equivalence, >72h mask
│   ├── runner.py                 # Deterministic run contract & SHA-256 / deferred inventory
│   ├── pilot_checks.py           # Deterministic automated checks for all 25 task IDs
│   ├── review.py                 # Human-review gate validation and promotion control
│   ├── model_runtime.py          # Provider-neutral backend (OllamaChatBackend, fail-closed gate)
│   ├── agents.py                 # Single/multi-agent runners, synthesis/handoff, JSON parser
│   ├── provenance.py             # run_manifest builder, SHA-256 verification, trace monotonicity
│   ├── scoring.py                # Workflow-quality scoring & descriptive/inferential reporting
│   └── stats.py                  # Paired nonparametric bootstrap CI & Holm-Bonferroni correction
├── scripts/                      # Executable audit, runner, scoring, and review-packet CLIs
├── data/catalog/                 # Tracked audit JSONs, baselines, comparison reports, review gates
├── data/runs/                    # Git-ignored execution outputs, artifacts, manifests, and traces
├── docs/                         # Protocol, dataset profile, handover, and generated reports
└── tests/                        # 52 automated contract, audit, provenance, scoring, & stats tests
```

---

## 3. Study Datasets & Physics/Domain Context

All scientific data remains **external and read-only** outside Git:

| Source ID | Location | Format & Volume | Role in Study |
| --- | --- | --- | --- |
| `insat_unet_pairs` | `D:\Projects\@GeoVision\Insat_data\unet_colab\data` | `train.npz` (1.42 GB, `5,082` patches), `test.npz` (0.61 GB, `2,197` patches) | Primary paired `(128, 128, 4)` `float16` INSAT inputs (`x_A`, `x_B`) and `int8` `precip_type` labels |
| `insat_benchmark_products` | `D:\Projects\@GeoVision\Insat_data\Benchmark` | `182` HDF5 files (8.57 GB) | Source INSAT-3D/3DR `3RIMG_L1C_SGP` & `3RIMG_L2B_CTP` metadata verification |
| `corrected_patch_collection` | `D:\Projects\@GeoVision\Insat_data\unet_patches\corrected` | `7,279` compressed `.npz` patches + `manifest.csv` | Per-patch parallax shift (`shift_median_km`, `shift_p95_km`), cloud fraction, ignore mask, and timing |
| `gpm_pygeoparallax` | `D:\Projects\@GeoVision\PyGeoParallax-IN\datasets` | `60` HDF5/HDF5 files visible (`3` GPM 2AKu India 2022 monsoon products profiled) | External GPM Ku-band precipitation reference & source discovery |

### 3.1 Channels, Normalization & Parallax Representations (`x_A` vs `x_B`)
- **Channels:** Four INSAT-3DR infrared/water-vapor brightness-temperature channels in order `(TIR1, TIR2, WV, MIR)`.
- **Normalization:** `(bt - 180.0) / 150.0` clipped to `[0.0, 1.0]` and stored as `float16` (`~0.1 K` quantization).
- **`x_A` (Uncorrected):** Original navigated INSAT-3DR L1C Mercator brightness temperatures.
- **`x_B` (Parallax-Corrected):** Generated by `PyGeoParallax-IN/scripts/build_unet_patches.py`:
  1. Estimates cloud-top height from `TIR1` (`BT < 270 K`) using the AFGL tropical profile.
  2. Applies 3D ellipsoid ray-tracing parallax correction for INSAT-3DR at `74° E`.
  3. Bucket-resamples onto the identical `(128, 128)` Mercator pixel grid (`highest pixel wins`, 1-cell IDW fill, nearest corrected fill on remaining empty cells flagged via `ignore`).
- **Verification ([data/catalog/paired_representation_audit.json](../data/catalog/paired_representation_audit.json)):**
  - `0` NaNs and `0` Infs across all `5,082` train and `2,197` test patches; exact `[0.0, 1.0]` bounds.
  - Across `50` sampled train + `50` sampled test patches compared directly against `BT_patches` and `unet_patches/corrected`: **`0.0` max error** vs `(bt - 180) / 150` normalization and `0` label/ignore-mask mismatches.
  - `manifest.csv` reconciles to the exact pixel (`5,082` train rows / `27,066,502` valid pixels; `2,197` test rows / `12,277,933` valid pixels).
  - `x_A` and `x_B` are confirmed **distinct** paired representations sharing the same `-99` mask: `57.81%` (`train`) and `58.05%` (`test`) pixel equality (`106` train and `37` test clear-sky patches are completely identical); overall MAE is `0.01144` (`~1.72 K`) in train and `0.01132` (`~1.70 K`) in test, with `MIR` changing most (`~2.65 K` / `~2.56 K`) and `WV` least (`~0.61 K` / `~0.60 K`).

### 3.2 Label Semantics & Class Imbalance ([data/catalog/label_audit.json](../data/catalog/label_audit.json))
The packed `.npz` arrays use `precip_type` (`int8`), which must **never** be confused with raw GPM codes (`0` no rain, `1` stratiform, `2` convective, `3` other, `-1` missing):

| Packed Value | Meaning | Scoring Policy | Train Valid Fraction | Test Valid Fraction |
| ---: | --- | --- | ---: | ---: |
| `-99` | Ignored (no GPM swath or no corrected data) | **Excluded** (`67.49%` train / `65.89%` test of all pixels) | — | — |
| `-1` | No rain | Valid | `88.89%` | `89.19%` |
| `1` | Stratiform | Valid | `7.63%` | `7.34%` |
| `3` | Deep convective | Valid | `1.54%` | `1.56%` |
| `4` | Shallow isolated | Valid | `0.48%` | `0.47%` |
| `5` | Shallow non-isolated | Valid | `1.46%` | `1.45%` |

Three downstream classification remappings are defined in [configs/datasets.yaml](configs/datasets.yaml):
- `fourclass`: `{1: 0, 3: 1, 4: 2, 5: 3}` (ignores `-99`, `-1`)
- `stratconv`: `{1: 0, >=2: 1}` (ignores `-99`, `-1`)
- `rain`: `{-1: 0, >=1: 1}` (ignores `-99`)

### 3.3 Geographic Scope, Temporal Windows & Option A Leakage Policy
Audited in [data/catalog/geographic_leakage_audit.json](../data/catalog/geographic_leakage_audit.json) and resolved in [docs/SPLIT_BOUNDARY_REVIEW.md](SPLIT_BOUNDARY_REVIEW.md):
- **Geographic domain:** India INSAT-3DR Mercator grid spanning `lat = [7.5043, 36.9975]`, `lon = [68.0105, 95.5733]` across `42` fixed grid tiles reused across years/seasons.
- **Temporal windows:** `train` spans `2018-06-01T00:45:00Z` to `2023-08-31T04:45:00Z` (`823` scenes); `test` spans `2023-09-01T03:45:00Z` to `2024-09-30T09:15:00Z` (`347` scenes).
- **Overlap checks:** `0` shared scenes, `0` shared patches, `0` shared GPM orbits, and `0` shared calendar days.
- **Boundary finding & Option A resolution:** The minimum train–test separation is `23.0 hours`, with `11` scene pairs within `72 hours` (`4` train scenes / `22` patches = `0.43%`; `5` test scenes / `38` patches = `1.73%`) and `17` exact-tile (`0.0 km`) spatiotemporal pairs separated by `57.5`–`71.0` hours across Aug 29–Sep 3, 2023. **Option A** was approved: external `.npz` files remain untouched, and evaluation pairs full `347`-scene metrics with a `>72h`-buffered sensitivity subset (`2,159` of `2,197` test patches) via `buffered_test_mask` in [src/metagentbench/audits.py](src/metagentbench/audits.py).

---

## 4. The 25-Task Benchmark Design

MetAgentBench defines **25 tasks** across **5 capability families** ([benchmark/tasks.yaml](benchmark/tasks.yaml), [benchmark/study_instances.yaml](benchmark/study_instances.yaml)):

| Family | Task IDs | Focus | Multi-Agent Roles Used (`ROLE_BY_TASK`) |
| --- | --- | --- | --- |
| Dataset Discovery | `DD-01` .. `DD-05` | Source cataloging, product comparison, variable/label semantics, acquisition manifest, fitness risks | `coordinator`, `data_steward`, (`science_analyst` on `DD-02`, `DD-05`), `verifier` |
| Preprocessing | `PP-01` .. `PP-05` | File integrity, `-99`/quality masks, UTC harmonization, Mercator resampling audit, normalization/remaps | `coordinator`, `data_steward`, (`processing_agent` on `PP-02..05`), `verifier` |
| Data Fusion | `DF-01` .. `DF-05` | `x_A`/`x_B` comparison, INSAT–GPM collocation, channel disagreement, feature lineage, sensitivity | `coordinator`, (`data_steward` on `DF-04`), `processing_agent`, (`science_analyst` on `DF-01..03,05`), `verifier` |
| Scientific Analysis | `SA-01` .. `SA-05` | Spatial domain, label distributions, rare convective regimes, temporal shift, traceable synthesis | `coordinator`, (`data_steward` on `SA-04`), `science_analyst`, `verifier` |
| Scientific Verification | `SV-01` .. `SV-05` | Bounds/domain rules, leakage audit, provenance audit, replayability audit, independent critique | `coordinator`, (`data_steward` on `SV-02..04`), (`processing_agent` on `SV-01..02`), (`science_analyst` on `SV-05`), `verifier` |

Five representative tasks (`DD-01`, `PP-02`, `DF-01`, `SA-02`, `SV-03`) formed the executable **pilot** ([benchmark/pilot_instances.yaml](benchmark/pilot_instances.yaml)). All `25` candidate reference checks pass deterministic automated validation (`25/25`) and have received human gate approval (`approved_for_reference_promotion` in [data/catalog/study_reference/review_gate.json](data/catalog/study_reference/review_gate.json)), documented in [docs/STUDY_REVIEW_PACKET.md](STUDY_REVIEW_PACKET.md).

---

## 5. Execution Arms, Local Runtime & Structured Deliverables

### 5.1 Local Model Configuration ([configs/agent_runtime.yaml](configs/agent_runtime.yaml))
- **Provider & model:** `ollama` running `qwen3:8b` locally at `http://localhost:11434` (`think: false`, `temperature: 0`, `network_access: false`).
- **Reproducibility budgets:** `max_tokens: 384`, `timeout_seconds: 300`, `max_parallel_tasks: 1`, `single_agent_max_requests_per_task: 1`, `multi_agent_max_requests_per_task: 5` (at most 1 request per declared role: `3` or `4` requests per task).

### 5.2 Single-Agent vs. Multi-Agent Pipeline ([src/metagentbench/agents.py](src/metagentbench/agents.py))
- **`single_agent` (`run_model_single_agent_instance`):** Receives `input_inventory`, `automated_check`, and `required_artifacts`; makes 1 call; emits `artifacts/single_agent.json`, `artifacts/<deliverable>.json`, `run_manifest.json`, and `single_agent_trace.jsonl`.
- **`multi_agent` (`run_model_coordinated_instance`):** Executes **3 stages within 1 request per role**:
  1. **Specialist(s)** (`data_steward`, `processing_agent`, `science_analyst`) inspect `input_inventory` and `automated_check` under role-specific instructions.
  2. **Coordinator synthesis** synthesizes `specialist_outputs` + `required_artifacts`, emits `coordinator.json` (`synthesized_from_roles`) and deliverable files `artifacts/<name>.json`, and logs `coordinator_synthesis_completed`.
  3. **Verifier handoff** audits `coordinator_synthesis`, `specialist_outputs`, `produced_deliverables`, and `automated_check`, emits `verifier.json` (`handoff_from_roles`), and logs `verifier_handoff_completed`.
- **Structured JSON & truncation resilience:** `_model_prompt` requests compact JSON (`summary`, `deliverables`, `assumptions`) under `240` tokens; `parse_structured_response` supports raw/fenced JSON, `_repair_truncated_json` for outputs clipped near 384 tokens, and Markdown heading fallback—materializing `artifacts/<name>.json` only from actual model output (`claims: []`, `ground_truth_status: "pending"`).

---

## 6. Workflow-Quality Scoring, Provenance & Statistical Protocol

### 6.1 Calibrated Workflow-Quality Metrics ([src/metagentbench/scoring.py](src/metagentbench/scoring.py))
`score_workflow_run` evaluates structural workflow quality without judging unverified scientific truth:

| Metric | What It Measures |
| --- | --- |
| `artifact_completeness` | Fraction of declared `required_artifacts` materialized as deliverables (`0.0` if role notes only; up to `1.0` when `<name>.json` deliverables are emitted) |
| `provenance_completeness` | Mean of `input_reference_coverage`, `artifact_prov_rate` (`backend` + references), and `text_source_citation_rate` (fraction of `input_files` cited in response text) |
| `evidence_quality` | `single_agent`: verification valid + substantive text/refs + embedded verification; `multi_agent`: verification valid + substantive text/refs + coordinator synthesis + verifier handoff |
| `reproducibility` | Trace present + role artifacts present + complete metadata (`backend`, `usage`, statuses) + `run.json`/`run_manifest.json`/`input_inventory` recorded |
| `limitation_quality` | `0.8 * substantive_text_limitation_rate + 0.2 * structured_assumption_rate` (filtering out boilerplate non-disclosures such as *"Missing evidence: None explicitly stated"*) |
| `trace_completeness` | All expected role started/completed pairs + `verification_completed` recorded in trace |
| `unsupported_claim_rate` | `0.0` when `claims == []`; `None` (pending human claim review) if unverified claims are emitted |

### 6.2 Replayability & Provenance Validation ([src/metagentbench/provenance.py](src/metagentbench/provenance.py))
`validate_run_provenance` verifies all five `required_provenance` fields from `configs/datasets.yaml` (`absolute_source_path`, `relative_file_identifier`, `checksum` or explicit `deferred_large_file`/`metadata_inventory_only`, `product_metadata`, `transformation_log`), checks monotonic UTC trace timestamps, checks `run_manifest.json` (`prompt_sha256` + `runtime_config`), and recomputes SHA-256 digests on disk for small files (`<= 64 MB`) to detect post-run drift.

### 6.3 Inferential Protocol ([src/metagentbench/stats.py](src/metagentbench/stats.py))
Per [configs/experiment_protocol.yaml](configs/experiment_protocol.yaml), `evaluate_inferential_comparison`:
- Computes **paired task-level nonparametric bootstrap 95% percentile CIs** (`1,000` resamples, `seed = 42`), **two-sided paired sign-flip permutation p-values**, and **Holm-Bonferroni adjusted p-values** (`alpha = 0.05`) across the 5 primary workflow metrics.
- **Fails closed** unless `instance_count >= 25` and `reference_gate_status == "approved_for_reference_promotion"` (so all 5-task pilot comparisons remain strictly descriptive).

---

## 7. Empirical Results Observed So Far

### 7.1 Deterministic Reference Baselines (Pixel Metrics, `-99` Excluded)
From [data/catalog/majority_baseline.json](../data/catalog/majority_baseline.json), [data/catalog/input_baseline.json](../data/catalog/input_baseline.json), and [data/catalog/split_sensitivity_baseline.json](../data/catalog/split_sensitivity_baseline.json):

| Baseline | Four-Class Acc / Macro-F1 | Strat/Conv Acc / Macro-F1 | Rain/No-Rain Acc / Macro-F1 |
| --- | ---: | ---: | ---: |
| `majority_label` (full `2,197` test patches) | `0.6787` / `0.2022` | `0.6787` / `0.4043` | `0.8919` / `0.4714` |
| `majority_label` (Option A `>72h`, `2,159` patches) | `0.6779` / `0.2020` | `0.6779` / `0.4040` | `0.8918` / `0.4714` |
| `nearest_centroid` `x_A` (full) | `0.4572` / `0.3092` | `0.6300` / `0.6095` | `0.7924` / `0.6488` |
| `nearest_centroid` `x_A` (Option A `>72h`) | `0.4546` / `0.3086` | `0.6289` / `0.6092` | `0.7915` / `0.6476` |
| `nearest_centroid` `x_B` (full) | `0.4545` / `0.3102` | `0.6282` / `0.6080` | `0.7921` / `0.6485` |
| `nearest_centroid` `x_B` (Option A `>72h`) | `0.4519` / `0.3096` | `0.6270` / `0.6075` | `0.7912` / `0.6473` |

*(Descriptive lower-bound references only; no causal or learned-model claims.)*

### 7.2 Approved 5-Task Pilot Comparison (`model-backed-comparison-20261207T180616Z`)
From [docs/MODEL_BACKED_COMPARISON_REPORT.md](MODEL_BACKED_COMPARISON_REPORT.md) (executed with `specialist(s) -> coordinator -> verifier`, prior to the JSON deliverable prompt update):

| Metric / Field | `single_agent` (mean, min..max) | `multi_agent` (mean, min..max) |
| --- | --- | --- |
| `artifact_completeness` | `0.000` (`0.000..0.000`) | `0.000` (`0.000..0.000`) |
| `provenance_completeness` | `0.953` (`0.833..1.000`) | `0.983` (`0.917..1.000`) |
| `evidence_quality` | `1.000` (`1.000..1.000`) | `1.000` (`1.000..1.000`) |
| `reproducibility` | `1.000` (`1.000..1.000`) | `1.000` (`1.000..1.000`) |
| `limitation_quality` | `0.640` (`0.000..0.800`) | `0.533` (`0.000..0.800`) |
| `trace_completeness` | `1.000` (`1.000..1.000`) | `1.000` (`1.000..1.000`) |
| `unsupported_claim_rate` | `0.000` (`0.000..0.000`) | `0.000` (`0.000..0.000`) |
| `text_source_citation_rate` (diagnostic) | `0.860` (`0.500..1.000`) | `0.950` (`0.750..1.000`) |
| Coordinator synthesis / Verifier handoff | `0/5` / `0/5` | `5/5` / `5/5` |
| Total requests / Total tokens | `5` / `5,040` (`3,456` + `1,584`) | `17` / `26,016` (`19,780` + `6,236`) |

### 7.3 Structured Deliverable Verification (`smoke-study-dd01-v2`)
After adding the compact JSON prompt and `run_manifest.json`, `STUDY-DD-01` on `qwen3:8b` (~3 minutes on CPU) achieved `artifact_completeness: 1.0` (`3/3` deliverables), `limitation_quality: 1.0` (`3` structured assumptions in `single_agent`, `9` across `multi_agent`), `provenance_completeness: 0.9167` vs `1.0`, `evidence_quality: 1.0`, `reproducibility: 1.0`, and `fully_replayable: True` while finishing well under the 384-token cap (`149` generated tokens for `single_agent`; `354` total across the `3` `multi_agent` calls).

---

## 8. Safeguards & Interpretation Rules

1. **No unreviewed ground truth:** `ground_truth_status` remains `pending`; candidate checks and model outputs are never promoted without explicit human review.
2. **No unapproved scientific claims:** `claims` lists remain `[]` and `scientific_validity_claimed` remains `false`; pilot runs must not be used for inferential p-values or claims of multi-agent superiority.
3. **Ignored-label policy:** `-99` is the declared missing/ignored mask; its presence in both train and test splits is expected masking, not leakage.
4. **Paired inputs vs. outputs:** `x_A` and `x_B` are paired input representations; causal superiority is not inferred from descriptive baseline differences.
5. **External data & failed-run preservation:** Large `.npz`/`.h5` files are never copied or silently hashed (`deferred_large_file` / `metadata_inventory_only`), and `data/runs/` outputs stay outside Git while preserving all traces.

---

## 9. Common Commands & Remaining Roadmap

### Useful Commands
```powershell
# Run full automated test suite (52 tests)
py -m pytest -q

# Refresh deterministic audits & Option A sensitivity baselines
py scripts/audit_datasets.py
py scripts/validate_study_inputs.py
py scripts/audit_labels.py
py scripts/audit_geographic_leakage.py
py scripts/verify_paired_representations.py
py scripts/run_split_sensitivity_baselines.py

# Check study reference gate & packet (currently 25/25 approved)
py scripts/run_study_evaluator.py
py scripts/build_study_review_packet.py

# Run the gated 25-task qwen3:8b comparison (resumable with --resume)
py scripts/run_study_comparison.py

# Score an approved 25-task run (workflow metrics + provenance + bootstrap/Holm)
py scripts/score_study_comparison.py --run-dir data/runs/<study-run-id>
```

### Remaining Final-Study Steps
1. **Execute the full 25-task `qwen3:8b` comparison** (`py scripts/run_study_comparison.py`, estimated ~75–100 min on CPU).
2. **Human-review the 25-task outputs & run statistical scoring** (`py scripts/score_study_comparison.py`).
3. **Conduct scientific interpretation & limitation review** and prepare the **IEEE SPACE 2027** paper, tables, figures, and reproducibility package.
