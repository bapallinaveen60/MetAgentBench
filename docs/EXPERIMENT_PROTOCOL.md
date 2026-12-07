# Experiment protocol

The study protocol is defined in [configs/experiment_protocol.yaml](../configs/experiment_protocol.yaml). It is a design document, not an experiment result.

## Research question

Can a multi-agent workflow analyze paired INSAT/GPM meteorological data with better evidence quality and reproducibility than simpler workflows?

## Comparison arms

The completed deterministic references are the label-majority baseline and nearest-centroid input baselines for `x_A` and `x_B`. The single-agent and multi-agent arms now have evidence-only deterministic stubs for contract testing; neither is a model-backed experiment. The human-reviewed reference arm remains pending, and the stubs must not be reported as completed agent experiments.

The selected local provider is Ollama with `qwen3:8b`. The runtime remains disabled until Ollama is installed, the model is pulled, and the local service is reachable at `http://localhost:11434`.

The local model is now installed and configured for a one-request smoke test. This does not enable the scientific pilot or constitute an experiment result.

## Controls

- Use the existing train/test split.
- Exclude `-99` ignored labels from pixel metrics.
- Do not use test data for model selection.
- Preserve all failed runs and traces.
- Record checksums or explicit deferred-checksum status.
- Do not promote candidate reference artifacts without human approval.

## Metrics

Pixel analyses use accuracy, macro F1, per-class F1, and CSI. Workflow analyses add artifact completeness, provenance, evidence quality, reproducibility, limitation quality, trace completeness, and unsupported-claim rate.

## Recorded MVP reporting decisions

- Confidence intervals: paired nonparametric bootstrap over benchmark task instances, 1,000 resamples, percentile 95% intervals, seed 42. Pixel values are not treated as independent task instances.
- Multiple comparisons: Holm-Bonferroni correction at alpha 0.05 for the primary workflow-quality metric family. Pilot outputs remain descriptive until the full evaluation design is enabled.
- Pilot compute budget: one sequential request per task for the single-agent arm and at most one request per declared role (maximum five) for the multi-agent arm; each request is capped at 384 output tokens, uses local `ollama:qwen3:8b`, has no network access, and runs without parallel tasks.

These decisions make the MVP comparison reproducible; they do not constitute experiment results. Full-registry reference artifacts, the single-agent implementation, the multi-agent implementation, and final human-review coverage remain incomplete.
