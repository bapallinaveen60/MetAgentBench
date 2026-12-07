# Study review packet (25 tasks)

This packet covers all 25 candidate study task checks and recorded human-review statuses. No task may be treated as benchmark ground truth or used for inferential 25-task testing while its review gate remains blocked.

- Candidate instances: 25
- Approved instances: 25
- Current gate status: `approved_for_reference_promotion`
- Split-boundary policy: `Option A approved` (full 347-scene test split + `>72h`-buffered sensitivity subset)

## Review protocol

For each instance, inspect the candidate JSON and the corresponding review JSON under `data/catalog/study_reference/reviews/`. Set `status` to `approved`, provide `reviewer` and `reviewed_at`, and mark every item in `review_checks` as `true` only after verifying evidence quality, artifact contracts, and scientific safeguards.

## STUDY-DD-01: Catalog the INSAT/GPM study inputs

- Task: `DD-01`
- Candidate artifact: `D:/Projects/@GeoVision/MetAgentBench/data/catalog/study_reference/STUDY-DD-01.json`
- Review record: `D:/Projects/@GeoVision/MetAgentBench/data/catalog/study_reference/reviews/STUDY-DD-01.json`
- Required deliverables: `dataset_catalog`, `source_provenance_table`, `limitation_register`
- Automated check: `True`
- Promotion status: `approved_for_reference_promotion`
- Review checks required:
  - `product_role_correctness`
  - `coverage_claims_supported`
  - `limitations_evidence_based`
- Current reviewer: user (chat approval)
- Current decision: approved

## STUDY-DD-02: Compare INSAT L1C, L2B, and GPM product documentation

- Task: `DD-02`
- Candidate artifact: `D:/Projects/@GeoVision/MetAgentBench/data/catalog/study_reference/STUDY-DD-02.json`
- Review record: `D:/Projects/@GeoVision/MetAgentBench/data/catalog/study_reference/reviews/STUDY-DD-02.json`
- Required deliverables: `comparison_matrix`, `recommendation_with_caveats`
- Automated check: `True`
- Promotion status: `approved_for_reference_promotion`
- Review checks required:
  - `comparison_accuracy`
  - `citation_precision`
  - `caveat_quality`
- Current reviewer: user (chat approval)
- Current decision: approved

## STUDY-DD-03: Resolve INSAT brightness-temperature and GPM label semantics

- Task: `DD-03`
- Candidate artifact: `D:/Projects/@GeoVision/MetAgentBench/data/catalog/study_reference/STUDY-DD-03.json`
- Review record: `D:/Projects/@GeoVision/MetAgentBench/data/catalog/study_reference/reviews/STUDY-DD-03.json`
- Required deliverables: `variable_mapping`, `unit_mapping`
- Automated check: `True`
- Promotion status: `approved_for_reference_promotion`
- Review checks required:
  - `mapping_accuracy`
  - `unit_consistency`
  - `raw_vs_packed_separation`
- Current reviewer: user (chat approval)
- Current decision: approved

## STUDY-DD-04: Build a reproducible data-access and inventory manifest

- Task: `DD-04`
- Candidate artifact: `D:/Projects/@GeoVision/MetAgentBench/data/catalog/study_reference/STUDY-DD-04.json`
- Review record: `D:/Projects/@GeoVision/MetAgentBench/data/catalog/study_reference/reviews/STUDY-DD-04.json`
- Required deliverables: `acquisition_plan`, `query_manifest`
- Automated check: `True`
- Promotion status: `approved_for_reference_promotion`
- Review checks required:
  - `plan_reproducibility`
  - `scope_alignment`
  - `constraint_coverage`
- Current reviewer: user (chat approval)
- Current decision: approved

## STUDY-DD-05: Detect dataset fitness and split-boundary risks

- Task: `DD-05`
- Candidate artifact: `D:/Projects/@GeoVision/MetAgentBench/data/catalog/study_reference/STUDY-DD-05.json`
- Review record: `D:/Projects/@GeoVision/MetAgentBench/data/catalog/study_reference/reviews/STUDY-DD-05.json`
- Required deliverables: `risk_register`, `go_no_go_assessment`
- Automated check: `True`
- Promotion status: `approved_for_reference_promotion`
- Review checks required:
  - `risk_recall`
  - `evidence_quality`
  - `decision_traceability`
- Current reviewer: user (chat approval)
- Current decision: approved

## STUDY-PP-01: Validate raw NPZ and HDF5 file integrity and schemas

- Task: `PP-01`
- Candidate artifact: `D:/Projects/@GeoVision/MetAgentBench/data/catalog/study_reference/STUDY-PP-01.json`
- Review record: `D:/Projects/@GeoVision/MetAgentBench/data/catalog/study_reference/reviews/STUDY-PP-01.json`
- Required deliverables: `integrity_report`, `normalized_metadata`
- Automated check: `True`
- Promotion status: `approved_for_reference_promotion`
- Review checks required:
  - `error_detection`
  - `report_completeness`
  - `reproducibility`
- Current reviewer: user (chat approval)
- Current decision: approved

## STUDY-PP-02: Validate ignored-pixel and quality masks

- Task: `PP-02`
- Candidate artifact: `D:/Projects/@GeoVision/MetAgentBench/data/catalog/study_reference/STUDY-PP-02.json`
- Review record: `D:/Projects/@GeoVision/MetAgentBench/data/catalog/study_reference/reviews/STUDY-PP-02.json`
- Required deliverables: `mask_summary`, `split_quality_table`, `issue_register`
- Automated check: `True`
- Promotion status: `approved_for_reference_promotion`
- Review checks required:
  - `ignore_policy_correct`
  - `quality_fields_interpreted`
  - `unresolved_cases_flagged`
- Current reviewer: user (chat approval)
- Current decision: approved

## STUDY-PP-03: Harmonize scene UTC time coordinates and boundary gaps

- Task: `PP-03`
- Candidate artifact: `D:/Projects/@GeoVision/MetAgentBench/data/catalog/study_reference/STUDY-PP-03.json`
- Review record: `D:/Projects/@GeoVision/MetAgentBench/data/catalog/study_reference/reviews/STUDY-PP-03.json`
- Required deliverables: `normalized_time_index`, `temporal_quality_report`
- Automated check: `True`
- Promotion status: `approved_for_reference_promotion`
- Review checks required:
  - `timestamp_accuracy`
  - `anomaly_detection`
  - `policy_traceability`
- Current reviewer: user (chat approval)
- Current decision: approved

## STUDY-PP-04: Document parallax resampling and grid alignment choices

- Task: `PP-04`
- Candidate artifact: `D:/Projects/@GeoVision/MetAgentBench/data/catalog/study_reference/STUDY-PP-04.json`
- Review record: `D:/Projects/@GeoVision/MetAgentBench/data/catalog/study_reference/reviews/STUDY-PP-04.json`
- Required deliverables: `aligned_grid`, `transformation_report`
- Automated check: `True`
- Promotion status: `approved_for_reference_promotion`
- Review checks required:
  - `grid_alignment`
  - `metadata_preservation`
  - `transformation_reproducibility`
- Current reviewer: user (chat approval)
- Current decision: approved

## STUDY-PP-05: Verify analysis-ready variable normalization and label remaps

- Task: `PP-05`
- Candidate artifact: `D:/Projects/@GeoVision/MetAgentBench/data/catalog/study_reference/STUDY-PP-05.json`
- Review record: `D:/Projects/@GeoVision/MetAgentBench/data/catalog/study_reference/reviews/STUDY-PP-05.json`
- Required deliverables: `analysis_dataset`, `derivation_catalog`
- Automated check: `True`
- Promotion status: `approved_for_reference_promotion`
- Review checks required:
  - `derivation_traceability`
  - `unit_validity`
  - `completeness`
- Current reviewer: user (chat approval)
- Current decision: approved

## STUDY-DF-01: Compare paired INSAT representations

- Task: `DF-01`
- Candidate artifact: `D:/Projects/@GeoVision/MetAgentBench/data/catalog/study_reference/STUDY-DF-01.json`
- Review record: `D:/Projects/@GeoVision/MetAgentBench/data/catalog/study_reference/reviews/STUDY-DF-01.json`
- Required deliverables: `schema_comparison`, `pairing_check`, `quality_difference_summary`
- Automated check: `True`
- Promotion status: `approved_for_reference_promotion`
- Review checks required:
  - `comparison_is_descriptive`
  - `transformations_are_traceable`
  - `limitations_are_stated`
- Current reviewer: user (chat approval)
- Current decision: approved

## STUDY-DF-02: Audit INSAT-to-GPM collocation and unmatched-pixel policy

- Task: `DF-02`
- Candidate artifact: `D:/Projects/@GeoVision/MetAgentBench/data/catalog/study_reference/STUDY-DF-02.json`
- Review record: `D:/Projects/@GeoVision/MetAgentBench/data/catalog/study_reference/reviews/STUDY-DF-02.json`
- Required deliverables: `collocation_table`, `representativeness_report`
- Automated check: `True`
- Promotion status: `approved_for_reference_promotion`
- Review checks required:
  - `match_validity`
  - `rejection_transparency`
  - `metadata_completeness`
- Current reviewer: user (chat approval)
- Current decision: approved

## STUDY-DF-03: Characterize channel-level disagreement between x_A and x_B

- Task: `DF-03`
- Candidate artifact: `D:/Projects/@GeoVision/MetAgentBench/data/catalog/study_reference/STUDY-DF-03.json`
- Review record: `D:/Projects/@GeoVision/MetAgentBench/data/catalog/study_reference/reviews/STUDY-DF-03.json`
- Required deliverables: `disagreement_report`, `source_comparison_table`
- Automated check: `True`
- Promotion status: `approved_for_reference_promotion`
- Review checks required:
  - `conflict_detection`
  - `uncertainty_awareness`
  - `explanation_quality`
- Current reviewer: user (chat approval)
- Current decision: approved

## STUDY-DF-04: Audit multi-source feature and manifest lineage

- Task: `DF-04`
- Candidate artifact: `D:/Projects/@GeoVision/MetAgentBench/data/catalog/study_reference/STUDY-DF-04.json`
- Review record: `D:/Projects/@GeoVision/MetAgentBench/data/catalog/study_reference/reviews/STUDY-DF-04.json`
- Required deliverables: `feature_table`, `feature_lineage`
- Automated check: `True`
- Promotion status: `approved_for_reference_promotion`
- Review checks required:
  - `lineage_completeness`
  - `schema_validity`
  - `missingness_transparency`
- Current reviewer: user (chat approval)
- Current decision: approved

## STUDY-DF-05: Quantify fusion and representation sensitivity on baseline metrics

- Task: `DF-05`
- Candidate artifact: `D:/Projects/@GeoVision/MetAgentBench/data/catalog/study_reference/STUDY-DF-05.json`
- Review record: `D:/Projects/@GeoVision/MetAgentBench/data/catalog/study_reference/reviews/STUDY-DF-05.json`
- Required deliverables: `sensitivity_table`, `interpretation`
- Automated check: `True`
- Promotion status: `approved_for_reference_promotion`
- Review checks required:
  - `alternative_coverage`
  - `numerical_reproducibility`
  - `interpretation_quality`
- Current reviewer: user (chat approval)
- Current decision: approved

## STUDY-SA-01: Characterize the spatial domain and Mercator tile coverage

- Task: `SA-01`
- Candidate artifact: `D:/Projects/@GeoVision/MetAgentBench/data/catalog/study_reference/STUDY-SA-01.json`
- Review record: `D:/Projects/@GeoVision/MetAgentBench/data/catalog/study_reference/reviews/STUDY-SA-01.json`
- Required deliverables: `spatial_summary`, `analyst_report`
- Automated check: `True`
- Promotion status: `approved_for_reference_promotion`
- Review checks required:
  - `question_alignment`
  - `numerical_support`
  - `limitation_quality`
- Current reviewer: user (chat approval)
- Current decision: approved

## STUDY-SA-02: Analyze precipitation-label distributions

- Task: `SA-02`
- Candidate artifact: `D:/Projects/@GeoVision/MetAgentBench/data/catalog/study_reference/STUDY-SA-02.json`
- Review record: `D:/Projects/@GeoVision/MetAgentBench/data/catalog/study_reference/reviews/STUDY-SA-02.json`
- Required deliverables: `distribution_table`, `class_mapping`, `interpretation_report`
- Automated check: `True`
- Promotion status: `approved_for_reference_promotion`
- Review checks required:
  - `descriptive_claims_supported`
  - `no_causal_claims`
  - `imbalance_limitations_reported`
- Current reviewer: user (chat approval)
- Current decision: approved

## STUDY-SA-03: Summarize convective and deep-convective class scarcity

- Task: `SA-03`
- Candidate artifact: `D:/Projects/@GeoVision/MetAgentBench/data/catalog/study_reference/STUDY-SA-03.json`
- Review record: `D:/Projects/@GeoVision/MetAgentBench/data/catalog/study_reference/reviews/STUDY-SA-03.json`
- Required deliverables: `event_catalog`, `event_summary`
- Automated check: `True`
- Promotion status: `approved_for_reference_promotion`
- Review checks required:
  - `event_definition_fidelity`
  - `detection_consistency`
  - `evidence_quality`
- Current reviewer: user (chat approval)
- Current decision: approved

## STUDY-SA-04: Compare train and test split regimes and temporal shift

- Task: `SA-04`
- Candidate artifact: `D:/Projects/@GeoVision/MetAgentBench/data/catalog/study_reference/STUDY-SA-04.json`
- Review record: `D:/Projects/@GeoVision/MetAgentBench/data/catalog/study_reference/reviews/STUDY-SA-04.json`
- Required deliverables: `comparison_table`, `interpretation`
- Automated check: `True`
- Promotion status: `approved_for_reference_promotion`
- Review checks required:
  - `comparability`
  - `statistical_support`
  - `interpretation_quality`
- Current reviewer: user (chat approval)
- Current decision: approved

## STUDY-SA-05: Synthesize a traceable pilot scientific status report

- Task: `SA-05`
- Candidate artifact: `D:/Projects/@GeoVision/MetAgentBench/data/catalog/study_reference/STUDY-SA-05.json`
- Review record: `D:/Projects/@GeoVision/MetAgentBench/data/catalog/study_reference/reviews/STUDY-SA-05.json`
- Required deliverables: `scientific_report`, `claim_evidence_map`
- Automated check: `True`
- Promotion status: `approved_for_reference_promotion`
- Review checks required:
  - `claim_traceability`
  - `factual_consistency`
  - `scientific_clarity`
- Current reviewer: user (chat approval)
- Current decision: approved

## STUDY-SV-01: Verify brightness-temperature bounds and packed-label domain rules

- Task: `SV-01`
- Candidate artifact: `D:/Projects/@GeoVision/MetAgentBench/data/catalog/study_reference/STUDY-SV-01.json`
- Review record: `D:/Projects/@GeoVision/MetAgentBench/data/catalog/study_reference/reviews/STUDY-SV-01.json`
- Required deliverables: `verification_report`, `flagged_records`
- Automated check: `True`
- Promotion status: `approved_for_reference_promotion`
- Review checks required:
  - `violation_detection`
  - `false_alarm_review`
  - `auditability`
- Current reviewer: user (chat approval)
- Current decision: approved

## STUDY-SV-02: Audit spatial, orbital, and temporal leakage across partitions

- Task: `SV-02`
- Candidate artifact: `D:/Projects/@GeoVision/MetAgentBench/data/catalog/study_reference/STUDY-SV-02.json`
- Review record: `D:/Projects/@GeoVision/MetAgentBench/data/catalog/study_reference/reviews/STUDY-SV-02.json`
- Required deliverables: `leakage_report`, `partition_diagnostics`
- Automated check: `True`
- Promotion status: `approved_for_reference_promotion`
- Review checks required:
  - `leakage_detection`
  - `test_coverage`
  - `risk_disclosure`
- Current reviewer: user (chat approval)
- Current decision: approved

## STUDY-SV-03: Audit provenance for a benchmark run

- Task: `SV-03`
- Candidate artifact: `D:/Projects/@GeoVision/MetAgentBench/data/catalog/study_reference/STUDY-SV-03.json`
- Review record: `D:/Projects/@GeoVision/MetAgentBench/data/catalog/study_reference/reviews/STUDY-SV-03.json`
- Required deliverables: `provenance_audit`, `missing_evidence_list`, `reproducibility_checklist`
- Automated check: `True`
- Promotion status: `approved_for_reference_promotion`
- Review checks required:
  - `evidence_is_sufficient`
  - `external_paths_are_explicit`
  - `results_are_not_overclaimed`
- Current reviewer: user (chat approval)
- Current decision: approved

## STUDY-SV-04: Audit replayability and checksum verification of model runs

- Task: `SV-04`
- Candidate artifact: `D:/Projects/@GeoVision/MetAgentBench/data/catalog/study_reference/STUDY-SV-04.json`
- Review record: `D:/Projects/@GeoVision/MetAgentBench/data/catalog/study_reference/reviews/STUDY-SV-04.json`
- Required deliverables: `reproduction_report`, `output_comparison`
- Automated check: `True`
- Promotion status: `approved_for_reference_promotion`
- Review checks required:
  - `reproduction_success`
  - `difference_accounting`
  - `environment_completeness`
- Current reviewer: user (chat approval)
- Current decision: approved

## STUDY-SV-05: Conduct an independent critique of the pilot comparison

- Task: `SV-05`
- Candidate artifact: `D:/Projects/@GeoVision/MetAgentBench/data/catalog/study_reference/STUDY-SV-05.json`
- Review record: `D:/Projects/@GeoVision/MetAgentBench/data/catalog/study_reference/reviews/STUDY-SV-05.json`
- Required deliverables: `critical_review`, `issue_severity_table`, `revision_recommendations`
- Automated check: `True`
- Promotion status: `approved_for_reference_promotion`
- Review checks required:
  - `issue_recall`
  - `issue_specificity`
  - `recommendation_actionability`
- Current reviewer: user (chat approval)
- Current decision: approved

## Blocking conditions

The 25-task study runner and inferential evaluation remain blocked until `approved_count == 25` and `review_gate.json` reaches `approved_for_reference_promotion`. Existing deterministic baselines and five-task pilot outputs remain descriptive only.
