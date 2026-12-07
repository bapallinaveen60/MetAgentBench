# Dataset profile

The study now uses the local datasets in the following two directories:

- `D:\Projects\@GeoVision\PyGeoParallax-IN\datasets`
- `D:\Projects\@GeoVision\Insat_data`

The files remain outside this repository. The benchmark records their paths and roles in [configs/datasets.yaml](../configs/datasets.yaml); it does not copy or modify the data.

## Observed MVP inputs

The most practical initial benchmark input is `Insat_data/unet_colab/data`:

- `train.npz`: 5,082 patches.
- `test.npz`: 2,197 patches.
- Both expose `x_A`, `x_B`, `precip_type`, `patch`, and `scene` arrays.
- The documented patch shape is `128 x 128 x 4` for the paired INSAT inputs.

This supports controlled agent tasks around dataset discovery, schema inspection, preprocessing review, parallax correction comparison, precipitation-type analysis, provenance, and scientific verification.

## Supporting sources

`Insat_data/Benchmark` contains 182 observed HDF5 products from the INSAT-3D/3DR L1C SGP and L2B CTP families. These should be used to verify variable names, geolocation, product metadata, and transformations rather than treating the derived `.npz` files as self-describing.

`Insat_data/unet_patches/corrected/manifest.csv` provides patch-level quality fields including cloud fraction, shift statistics, ignored-label fraction, valid-label counts, and TIR change indicators. These are useful inputs for preprocessing and verification tasks.

`PyGeoParallax-IN/datasets` contains three visible GPM Ku-band HDF5 files under the India 2022 monsoon collection. Their exact product metadata, checksums, and relationship to each INSAT scene must be recorded during dataset-catalog work.

## Label audit findings

The current NPZ label audit reports the same observed values in both splits: `-99`, `-1`, `1`, `3`, `4`, and `5`. The local training code and dataset README define these packed labels as `-99` ignored, `-1` no rain, `1` stratiform, `3` deep convective, `4` shallow isolated, and `5` shallow non-isolated. The ignored value accounts for approximately 67.5% of training pixels and 65.9% of test pixels. The audit output is [data/catalog/label_audit.json](../data/catalog/label_audit.json).

The raw GPM reader in PyGeoParallax-IN uses a different code system (`0` no rain, `1` stratiform, `2` convective, `3` other, `-1` missing). The benchmark must keep raw-product codes separate from the packed labels used by the INSAT `.npz` files.

The paired `x_A` and `x_B` arrays are schema-aligned with `precip_type`, but pixel-value equivalence has not yet been independently checked. Existing model comparison files remain prior analysis artifacts, not ground truth.

## Deterministic baseline

A global train-label-majority baseline has been run as a lower-bound reference. It uses no image features and excludes `-99` pixels:

- Four-class: majority `stratiform`; accuracy `0.6787`; macro F1 `0.2022`.
- Stratiform/convective: majority `stratiform`; accuracy `0.6787`; macro F1 `0.4043`.
- Rain/no-rain: majority `no_rain`; accuracy `0.8919`; macro F1 `0.4714`.

These are baseline measurements, not multi-agent or learned-model results. The full report is [data/catalog/majority_baseline.json](../data/catalog/majority_baseline.json).

An input-aware nearest-centroid baseline was also run independently for `x_A` and `x_B` using the four brightness-temperature channels. Results are evaluated only on valid test pixels:

- `x_A` four-class: accuracy `0.4572`; macro F1 `0.3092`.
- `x_B` four-class: accuracy `0.4545`; macro F1 `0.3102`.
- `x_A` stratiform/convective: accuracy `0.6300`; macro F1 `0.6095`.
- `x_B` stratiform/convective: accuracy `0.6282`; macro F1 `0.6080`.
- `x_A` rain/no-rain: accuracy `0.7924`; macro F1 `0.6488`.
- `x_B` rain/no-rain: accuracy `0.7921`; macro F1 `0.6485`.

This is a deterministic feature baseline, not a trained neural model or multi-agent result. The complete report is [data/catalog/input_baseline.json](../data/catalog/input_baseline.json).

## Reproducibility rules

- Treat all external paths as read-only.
- Do not commit the data or generated model outputs to this repository.
- Record checksums and relative file identifiers in each run manifest.
- Keep the existing train/test split unchanged until leakage and scene overlap are independently reviewed.
- Treat existing U-Net comparison JSON files as prior analysis artifacts, not benchmark ground truth.
- Do not report scientific performance until reference procedures and baselines are reviewed.
