# MetAgentBench MVP

## Research intent

The benchmark evaluates whether a multi-agent architecture can complete meteorological analysis workflows over satellite and complementary Earth-observation data while exposing provenance, uncertainty, and scientific checks. The MVP measures workflow quality and evidence quality before attempting broad claims about general intelligence.

## Scope

The first release contains 25 tasks, five per capability family:

1. Dataset discovery
2. Preprocessing
3. Data fusion
4. Scientific analysis
5. Scientific verification

Each task has a structured input description, required output artifact, evidence requirements, metrics, and a `ground_truth_status`. The status must remain `pending` until an independently reviewed reference artifact exists.

## Practical MVP boundary

In scope:

- A stable YAML task registry.
- Deterministic task IDs and versioning.
- File-based inputs and outputs so runs are reproducible locally or in a hybrid environment.
- Agent trace capture: tool calls, source identifiers, transformations, assumptions, and final claims.
- Human-reviewable scoring sheets.

Out of scope for the scaffold:

- Selecting a final satellite product or date range.
- Downloading external data.
- Generating labels, answers, or baseline results.
- Implementing the full multi-agent orchestrator.

## Proposed agent roles

- **Coordinator:** decomposes a task, assigns work, and merges artifacts.
- **Data steward:** discovers sources, checks metadata, and records provenance.
- **Processing agent:** performs reprojection, quality masking, temporal alignment, and derived-variable preparation.
- **Science analyst:** computes meteorological diagnostics and explains limitations.
- **Verifier:** checks units, physical plausibility, citations, uncertainty, and reproducibility.

## Run contract

Every run should write a directory containing:

```text
run.json              task ID, benchmark version, agent configuration
input_manifest.json   immutable input identifiers and checksums
trace.jsonl           ordered actions and tool results
artifacts/            tables, figures, notebooks, or reports
claims.json           claims linked to evidence and uncertainty
review.json           metric scores and reviewer notes
```

## Acceptance criteria

- All 25 tasks load from one registry and have unique IDs.
- Every task declares an output artifact, evidence requirements, and measurable metrics.
- No task is scored until its reference artifact and review protocol are recorded.
- A run can be replayed from its input manifest without relying on hidden state.
- Failed checks are preserved rather than silently repaired.

## Decisions and open blockers

- **Decision:** use YAML for the initial registry because it is diffable and readable by both researchers and tooling.
- **Decision:** keep ground truth separate from task prompts to avoid accidentally embedding answers in benchmark instances.
- **Blocker:** final datasets, geographic scope, temporal windows, and authoritative reference procedures are not yet selected.
- **Blocker:** baseline implementations and compute budget are not yet defined.
