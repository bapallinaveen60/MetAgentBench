# Experiment protocol

The study protocol is defined in [configs/experiment_protocol.yaml](../configs/experiment_protocol.yaml). It is a design document, not an experiment result.

## Research question

Can a multi-agent workflow analyze paired INSAT/GPM meteorological data with better evidence quality and reproducibility than simpler workflows?

## Comparison arms

The completed deterministic references are the label-majority baseline and nearest-centroid input baselines for `x_A` and `x_B`. The single-agent arm, human-reviewed reference arm, and full multi-agent arm remain pending. The current coordinator is an evidence-only deterministic role stub and must not be reported as a completed multi-agent experiment.

## Controls

- Use the existing train/test split.
- Exclude `-99` ignored labels from pixel metrics.
- Do not use test data for model selection.
- Preserve all failed runs and traces.
- Record checksums or explicit deferred-checksum status.
- Do not promote candidate reference artifacts without human approval.

## Metrics

Pixel analyses use accuracy, macro F1, per-class F1, and CSI. Workflow analyses add artifact completeness, provenance, evidence quality, reproducibility, limitation quality, trace completeness, and unsupported-claim rate.

## Open decisions

Confidence-interval resampling, multiple-comparison correction, compute budget, single-agent implementation, and human-review completion remain open. No new scientific experiment should be described as completed until these decisions are recorded.
