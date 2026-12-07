from pathlib import Path

import numpy as np

from metagentbench.labels import audit_npz_labels, compare_class_distributions


def test_audit_npz_labels_counts_ignore_value(tmp_path: Path):
    path = tmp_path / "labels.npz"
    np.savez(path, precip_type=np.asarray([[0, 1, -99, 1]], dtype=np.int8))
    result = audit_npz_labels(path)
    assert result["unique_values"] == [-99, 0, 1]
    assert result["ignored_pixels"] == 1
    assert result["valid_class_counts"] == {"0": 1, "1": 2}


def test_compare_class_distributions_returns_fractions():
    train = {"valid_pixels": 4, "valid_class_counts": {"0": 1, "1": 3}}
    test = {"valid_pixels": 2, "valid_class_counts": {"0": 1, "1": 1}}
    result = compare_class_distributions(train, test)
    assert result["0"] == {"train_fraction": 0.25, "test_fraction": 0.5}
