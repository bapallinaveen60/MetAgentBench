# Pilot benchmark

The first executable pilot contains five instances, one from each benchmark family. The instance contracts are in [benchmark/pilot_instances.yaml](../benchmark/pilot_instances.yaml).

## Pilot policy

- Inputs point to the existing external datasets and local audit artifacts.
- Agents must report source identifiers, transformations, assumptions, and limitations.
- Every output is evaluated for both artifact completeness and evidence quality.
- Reference artifacts remain pending until independently reviewed.
- The pilot does not authorize model training or scientific claims by itself.

## Execution order

1. `PILOT-DD-01` establishes the source catalog.
2. `PILOT-PP-02` validates masks and quality fields.
3. `PILOT-DF-01` checks the paired input representations.
4. `PILOT-SA-02` analyzes label distributions using the verified mapping.
5. `PILOT-SV-03` audits provenance across the preceding artifacts.

## Acceptance gate

The pilot is ready for agent execution when all declared input paths exist, automated checks pass, and a reviewer has approved the reference procedure for each instance. A successful run must preserve its trace and artifacts even when a check fails.

## Harness

Run the automated pilot checks with:

```powershell
py scripts/run_pilot_checks.py
```

Each instance writes `run.json`, `trace.jsonl`, and `review.json`. Large external files receive a deferred checksum status rather than being copied or silently hashed; directory inputs receive a metadata inventory. Human review remains pending until a reviewer completes `review.json`.

Run the task-specific checks with:

```powershell
py scripts/run_pilot_evaluator.py
```

This writes candidate reference artifacts under `data/catalog/pilot_reference/`. They are evidence summaries for review, not ground truth.

Run the deterministic coordinator with:

```powershell
py scripts/run_pilot_agents.py
```

The initial coordinator uses role stubs that collect existing evidence only. It does not generate scientific claims, train a model, or replace human review.

Check the promotion gate with:

```powershell
py scripts/check_review_gate.py
```

Candidate artifacts remain blocked until a reviewer records an approved status, reviewer identity, timestamp, and `true` for every review criterion.

Generate the reviewer packet with:

```powershell
py scripts/build_review_packet.py
```
