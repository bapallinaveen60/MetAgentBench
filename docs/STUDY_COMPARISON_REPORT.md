# Full 25-task study comparison report

> **Safeguards:** Workflow-quality comparison with paired bootstrap CIs and Holm-Bonferroni correction enabled across 25 reviewed study instances. `ground_truth_status` remains `pending` and `scientific_validity_claimed` is `false`; do not treat workflow metrics as evidence of scientific truth.

## Run and approval metadata

- Run ID: `study-comparison-20261208T115713Z`
- Report status: `study_comparison_inferential_workflow_metrics_no_scientific_claims`
- Human review status: `approved_for_scoring` (user (chat approval), 2026-12-08 (chat confirmation))
- Study instances scored: 25 (50 arm-task rows)
- Ground truth status: `pending`
- Inferential testing enabled: `True`

## Arm-level descriptive workflow metrics

| Metric | single_agent mean (min..max) | multi_agent mean (min..max) |
| --- | --- | --- |
| `artifact_completeness` | 1.000 (1.000..1.000) | 1.000 (1.000..1.000) |
| `provenance_completeness` | 0.936 (0.667..1.000) | 0.970 (0.667..1.000) |
| `evidence_quality` | 1.000 (1.000..1.000) | 1.000 (1.000..1.000) |
| `reproducibility` | 1.000 (1.000..1.000) | 1.000 (1.000..1.000) |
| `limitation_quality` | 1.000 (1.000..1.000) | 0.968 (0.200..1.000) |
| `trace_completeness` | 1.000 (1.000..1.000) | 1.000 (1.000..1.000) |
| `unsupported_claim_rate` | 0.000 (0.000..0.000) | 0.000 (0.000..0.000) |
| `role_artifact_completeness` (diagnostic) | 1.000 (1.000..1.000) | 1.000 (1.000..1.000) |
| `text_source_citation_rate` (diagnostic) | 0.809 (0.000..1.000) | 0.909 (0.000..1.000) |

## Compute and token usage summary

| Summary field | single_agent | multi_agent |
| --- | --- | --- |
| Total model requests | 25 | 88 |
| Mean requests / task | 1.0 | 3.52 |
| Total prompt tokens | 26126 | 107754 |
| Total generated tokens | 3194 | 8279 |
| Total tokens | 29320 | 116033 |
| Mean total tokens / task | 1172.8 | 4641.32 |
| Total response chars | 14702 | 36554 |
| Mean response chars / task | 588.08 | 1462.16 |

## Per-instance scored rows

| Instance | Arm | Requests | Tokens (prompt/eval) | Artifact | Provenance | Evidence | Repro | Limitation | Trace | Citation rate |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `STUDY-DD-01` | `single_agent` | 1 | 832/145 | 1.00 | 0.92 | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 |
| `STUDY-DD-01` | `multi_agent` | 3 | 3104/354 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| `STUDY-DD-02` | `single_agent` | 1 | 1397/131 | 1.00 | 0.75 | 1.00 | 1.00 | 1.00 | 1.00 | 0.25 |
| `STUDY-DD-02` | `multi_agent` | 4 | 6641/523 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| `STUDY-DD-03` | `single_agent` | 1 | 1265/134 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| `STUDY-DD-03` | `multi_agent` | 3 | 4233/294 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| `STUDY-DD-04` | `single_agent` | 1 | 1264/118 | 1.00 | 0.89 | 1.00 | 1.00 | 1.00 | 1.00 | 0.67 |
| `STUDY-DD-04` | `multi_agent` | 3 | 4216/216 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| `STUDY-DD-05` | `single_agent` | 1 | 1301/123 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| `STUDY-DD-05` | `multi_agent` | 4 | 6041/376 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| `STUDY-PP-01` | `single_agent` | 1 | 1256/128 | 1.00 | 0.92 | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 |
| `STUDY-PP-01` | `multi_agent` | 3 | 4301/294 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| `STUDY-PP-02` | `single_agent` | 1 | 584/150 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| `STUDY-PP-02` | `multi_agent` | 4 | 3266/422 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| `STUDY-PP-03` | `single_agent` | 1 | 946/143 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| `STUDY-PP-03` | `multi_agent` | 4 | 4475/316 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| `STUDY-PP-04` | `single_agent` | 1 | 940/109 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| `STUDY-PP-04` | `multi_agent` | 4 | 4427/302 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| `STUDY-PP-05` | `single_agent` | 1 | 1186/123 | 1.00 | 0.67 | 1.00 | 1.00 | 1.00 | 1.00 | 0.00 |
| `STUDY-PP-05` | `multi_agent` | 4 | 5434/286 | 1.00 | 0.89 | 1.00 | 1.00 | 1.00 | 1.00 | 0.67 |
| `STUDY-DF-01` | `single_agent` | 1 | 543/149 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| `STUDY-DF-01` | `multi_agent` | 4 | 3028/397 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| `STUDY-DF-02` | `single_agent` | 1 | 1012/128 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| `STUDY-DF-02` | `multi_agent` | 4 | 4868/359 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| `STUDY-DF-03` | `single_agent` | 1 | 770/114 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| `STUDY-DF-03` | `multi_agent` | 4 | 3800/312 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| `STUDY-DF-04` | `single_agent` | 1 | 1012/119 | 1.00 | 0.89 | 1.00 | 1.00 | 1.00 | 1.00 | 0.67 |
| `STUDY-DF-04` | `multi_agent` | 4 | 4752/352 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| `STUDY-DF-05` | `single_agent` | 1 | 768/116 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| `STUDY-DF-05` | `multi_agent` | 4 | 3723/325 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| `STUDY-SA-01` | `single_agent` | 1 | 1203/116 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| `STUDY-SA-01` | `multi_agent` | 3 | 4079/265 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| `STUDY-SA-02` | `single_agent` | 1 | 921/134 | 1.00 | 0.67 | 1.00 | 1.00 | 1.00 | 1.00 | 0.00 |
| `STUDY-SA-02` | `multi_agent` | 3 | 3362/354 | 1.00 | 0.67 | 1.00 | 1.00 | 1.00 | 1.00 | 0.00 |
| `STUDY-SA-03` | `single_agent` | 1 | 1443/100 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| `STUDY-SA-03` | `multi_agent` | 3 | 4890/307 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| `STUDY-SA-04` | `single_agent` | 1 | 1443/140 | 1.00 | 0.89 | 1.00 | 1.00 | 1.00 | 1.00 | 0.67 |
| `STUDY-SA-04` | `multi_agent` | 4 | 6799/449 | 1.00 | 0.89 | 1.00 | 1.00 | 1.00 | 1.00 | 0.67 |
| `STUDY-SA-05` | `single_agent` | 1 | 1483/115 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| `STUDY-SA-05` | `multi_agent` | 3 | 4953/280 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| `STUDY-SV-01` | `single_agent` | 1 | 929/133 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| `STUDY-SV-01` | `multi_agent` | 3 | 3242/246 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| `STUDY-SV-02` | `single_agent` | 1 | 976/134 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| `STUDY-SV-02` | `multi_agent` | 4 | 4686/366 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| `STUDY-SV-03` | `single_agent` | 1 | 968/142 | 1.00 | 0.93 | 1.00 | 1.00 | 1.00 | 1.00 | 0.80 |
| `STUDY-SV-03` | `multi_agent` | 3 | 3414/285 | 1.00 | 0.80 | 1.00 | 1.00 | 0.20 | 1.00 | 0.40 |
| `STUDY-SV-04` | `single_agent` | 1 | 709/115 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| `STUDY-SV-04` | `multi_agent` | 3 | 2541/225 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| `STUDY-SV-05` | `single_agent` | 1 | 975/135 | 1.00 | 0.89 | 1.00 | 1.00 | 1.00 | 1.00 | 0.67 |
| `STUDY-SV-05` | `multi_agent` | 3 | 3479/374 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |

## Coordination inspection and workflow gaps

- Deliverable artifact_completeness averaged 1.0 for single_agent versus 1.0 for multi_agent (role_artifact_completeness: 1.0 vs 1.0).
- Multi-agent coordinator synthesis count is 25/25 and verifier handoff count is 25/25: specialist outputs were passed to coordinator synthesis and then to verifier handoff.
- In-text source citation rate averaged 0.8087 for single_agent versus 0.9093 for multi_agent.
- Outputs preserve claims_count=0 across all scored rows and capture 339 structured assumptions across role artifacts.

## Inferential comparison (paired bootstrap & Holm-Bonferroni)

- Paired instances: 25 (resamples=1000, seed=42, alpha=0.05)

| Metric | Mean diff (B - A) | 95% Bootstrap CI | Unadjusted p | Holm adjusted p | Significant |
| --- | ---: | --- | ---: | ---: | --- |
| `artifact_completeness` | 0.0000 | [0.0000, 0.0000] | 1.000000 | 1.000000 | `False` |
| `provenance_completeness` | 0.0336 | [0.0040, 0.0649] | 0.054395 | 0.271975 | `False` |
| `evidence_quality` | 0.0000 | [0.0000, 0.0000] | 1.000000 | 1.000000 | `False` |
| `reproducibility` | 0.0000 | [0.0000, 0.0000] | 1.000000 | 1.000000 | `False` |
| `limitation_quality` | -0.0320 | [-0.0960, 0.0000] | 1.000000 | 1.000000 | `False` |

## Safeguards and next gates

- `ground_truth_status` remains `pending`; neither arm's outputs are benchmark ground truth.
- `-99` is the declared ignored label; its presence in both splits is expected masking, not leakage.
- `x_A` and `x_B` are paired input representations, not model outputs.
- Full 25-task controlled comparison and bootstrap/Holm inferential testing remain gated on independently reviewed reference artifacts and leakage/transformation verification.
