# Model-backed pilot comparison report

> **Safeguards:** Descriptive workflow-quality report only. `ground_truth_status` remains `pending`, `scientific_validity_claimed` is `false`, and inferential testing (bootstrap CIs and Holm-Bonferroni correction) is disabled for the five-task pilot. Do not treat pilot metrics as evidence of scientific performance or multi-agent superiority.

## Run and approval metadata

- Run ID: `model-backed-comparison-20261207T180616Z`
- Report status: `descriptive_pilot_comparison_no_scientific_claims`
- Human review status: `approved_for_scoring` (user (chat approval), 2026-12-08 (chat confirmation))
- Pilot instances scored: 5 (10 arm-task rows)
- Ground truth status: `pending`
- Inferential testing enabled: `False`

## Arm-level descriptive workflow metrics

| Metric | single_agent mean (min..max) | multi_agent mean (min..max) |
| --- | --- | --- |
| `artifact_completeness` | 0.000 (0.000..0.000) | 0.000 (0.000..0.000) |
| `provenance_completeness` | 0.953 (0.833..1.000) | 0.983 (0.917..1.000) |
| `evidence_quality` | 1.000 (1.000..1.000) | 1.000 (1.000..1.000) |
| `reproducibility` | 1.000 (1.000..1.000) | 1.000 (1.000..1.000) |
| `limitation_quality` | 0.640 (0.000..0.800) | 0.533 (0.000..0.800) |
| `trace_completeness` | 1.000 (1.000..1.000) | 1.000 (1.000..1.000) |
| `unsupported_claim_rate` | 0.000 (0.000..0.000) | 0.000 (0.000..0.000) |
| `role_artifact_completeness` (diagnostic) | 1.000 (1.000..1.000) | 1.000 (1.000..1.000) |
| `text_source_citation_rate` (diagnostic) | 0.860 (0.500..1.000) | 0.950 (0.750..1.000) |

## Compute and token usage summary

| Summary field | single_agent | multi_agent |
| --- | --- | --- |
| Total model requests | 5 | 17 |
| Mean requests / task | 1.0 | 3.4 |
| Total prompt tokens | 3456 | 19780 |
| Total generated tokens | 1584 | 6236 |
| Total tokens | 5040 | 26016 |
| Mean total tokens / task | 1008.0 | 5203.2 |
| Total response chars | 5578 | 22578 |
| Mean response chars / task | 1115.6 | 4515.6 |

## Per-instance scored rows

| Instance | Arm | Requests | Tokens (prompt/eval) | Artifact | Provenance | Evidence | Repro | Limitation | Trace | Citation rate |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `PILOT-DD-01` | `single_agent` | 1 | 753/336 | 0.00 | 1.00 | 1.00 | 1.00 | 0.80 | 1.00 | 1.00 |
| `PILOT-DD-01` | `multi_agent` | 3 | 3406/1013 | 0.00 | 1.00 | 1.00 | 1.00 | 0.80 | 1.00 | 1.00 |
| `PILOT-PP-02` | `single_agent` | 1 | 507/265 | 0.00 | 1.00 | 1.00 | 1.00 | 0.80 | 1.00 | 1.00 |
| `PILOT-PP-02` | `multi_agent` | 4 | 4053/1383 | 0.00 | 1.00 | 1.00 | 1.00 | 0.80 | 1.00 | 1.00 |
| `PILOT-DF-01` | `single_agent` | 1 | 465/350 | 0.00 | 1.00 | 1.00 | 1.00 | 0.80 | 1.00 | 1.00 |
| `PILOT-DF-01` | `multi_agent` | 4 | 4251/1536 | 0.00 | 1.00 | 1.00 | 1.00 | 0.80 | 1.00 | 1.00 |
| `PILOT-SA-02` | `single_agent` | 1 | 844/249 | 0.00 | 0.83 | 1.00 | 1.00 | 0.80 | 1.00 | 0.50 |
| `PILOT-SA-02` | `multi_agent` | 3 | 3956/1152 | 0.00 | 0.92 | 1.00 | 1.00 | 0.27 | 1.00 | 0.75 |
| `PILOT-SV-03` | `single_agent` | 1 | 887/384 | 0.00 | 0.93 | 1.00 | 1.00 | 0.00 | 1.00 | 0.80 |
| `PILOT-SV-03` | `multi_agent` | 3 | 4114/1152 | 0.00 | 1.00 | 1.00 | 1.00 | 0.00 | 1.00 | 1.00 |

## Coordination inspection and workflow gaps

- Both arms scored 0.0 on deliverable artifact_completeness because neither arm emitted the named task deliverables declared in benchmark/pilot_instances.yaml; both scored 1.0 on role_artifact_completeness.
- Multi-agent coordinator synthesis count is 5/5 and verifier handoff count is 5/5: specialist outputs were passed to coordinator synthesis and then to verifier handoff.
- In-text source citation rate averaged 0.86 for single_agent versus 0.95 for multi_agent.
- All role outputs preserve claims: [] and assumptions: []; limitation disclosures were expressed in plain-text response_text rather than structured assumptions lists.

## Safeguards and next gates

- `ground_truth_status` remains `pending`; neither arm's outputs are benchmark ground truth.
- `-99` is the declared ignored label; its presence in both splits is expected masking, not leakage.
- `x_A` and `x_B` are paired input representations, not model outputs.
- Full 25-task controlled comparison and bootstrap/Holm inferential testing remain gated on independently reviewed reference artifacts and leakage/transformation verification.
