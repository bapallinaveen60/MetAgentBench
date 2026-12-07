# Split-boundary geographic & temporal leakage review

This review summarizes the boundary-transition findings from [data/catalog/geographic_leakage_audit.json](../data/catalog/geographic_leakage_audit.json) without modifying the external `train.npz` or `test.npz` files.

## Observed boundary counts

- **Train window:** `2018-06-01T00:45:00Z` to `2023-08-31T04:45:00Z` (`823` scenes, `5,082` patches)
- **Test window:** `2023-09-01T03:45:00Z` to `2024-09-30T09:15:00Z` (`347` scenes, `2,197` patches)
- **Exact overlaps:** `0` shared scenes, `0` shared patches, `0` shared GPM orbits, `0` shared calendar days
- **Minimum train-test time gap:** `23.0 hours` (`2023-08-31T04:45:00Z` vs `2023-09-01T03:45:00Z`)
- **Pairs within 72 hours:**
  - `11` `(train_scene, test_scene)` pairs involving `4` train scenes (`22` patches, `0.43%` of train) and `5` test scenes (`38` patches, `1.73%` of test)
  - `17` exact-tile (`0.0 km` center distance) `(train_patch, test_patch)` pairs separated by `57.5`–`71.0` hours, involving `15` unique train patches and `16` unique test patches across `2023-08-29` / `2023-08-31` and `2023-09-01`–`2023-09-03`

## Options for benchmark governance

1. **Option A (Strict `>72h` evaluation filter — recommended for final 25-task sensitivity check):** Keep the external `.npz` files untouched, and evaluate test scores both on all `347` test scenes and on a `>72h`-buffered subset excluding the `5` test scenes (`38` patches, `1.73%`) from `2023-09-01` through `2023-09-03`.
2. **Option B (Retain fixed existing split as-is):** Preserve full parity with the upstream U-Net split (`5,082` train / `2,197` test) and disclose the `11` boundary scene pairs (`57.5`–`71.0h` for exact-tile matches) as an explicit benchmark limitation.

## Decision status

- **Decision:** `Option A approved` (strict `>72h` evaluation sensitivity filter alongside the unchanged full split)
- **Reviewer:** `user (chat approval)`
- **Reviewed at:** `2026-12-08 (chat confirmation)`
- **External split policy:** Existing `train.npz` and `test.npz` remain unmodified. Evaluation scripts report full `347`-scene test metrics alongside `>72h`-buffered metrics excluding the `5` test scenes (`38` patches, `1.73%`) from `2023-09-01` through `2023-09-03`.
