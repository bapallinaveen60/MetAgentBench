import csv
from pathlib import Path

import numpy as np

from metagentbench.data import validate_paired_npz, validate_patch_manifest


def write_npz(path: Path, scenes: list[str], patches: list[str]) -> None:
    np.savez(
        path,
        x_A=np.zeros((len(scenes), 4, 4, 4), dtype=np.float16),
        x_B=np.zeros((len(scenes), 4, 4, 4), dtype=np.float16),
        precip_type=np.zeros((len(scenes), 4, 4), dtype=np.int8),
        scene=np.asarray(scenes),
        patch=np.asarray(patches),
    )


def test_validate_paired_npz_accepts_disjoint_splits(tmp_path: Path):
    write_npz(tmp_path / "train.npz", ["scene-a"], ["patch-a"])
    write_npz(tmp_path / "test.npz", ["scene-b"], ["patch-b"])
    result = validate_paired_npz(tmp_path / "train.npz", tmp_path / "test.npz")
    assert result["valid"]
    assert result["scene_overlap"] == []
    assert result["patch_overlap"] == []


def test_validate_paired_npz_rejects_scene_overlap(tmp_path: Path):
    write_npz(tmp_path / "train.npz", ["same-scene"], ["patch-a"])
    write_npz(tmp_path / "test.npz", ["same-scene"], ["patch-b"])
    result = validate_paired_npz(tmp_path / "train.npz", tmp_path / "test.npz")
    assert not result["valid"]
    assert result["scene_overlap"] == ["same-scene"]


def test_validate_patch_manifest_checks_fields_and_files(tmp_path: Path):
    patch_root = tmp_path / "patches"
    (patch_root / "train").mkdir(parents=True)
    (patch_root / "train" / "patch-a.npz").touch()
    fields = [
        "patch", "split", "scene", "frac_cloudy", "shift_median_km",
        "shift_p95_km", "frac_ignore", "labels_valid", "labels_ignored",
        "frac_tir1_changed_1K", "seconds",
    ]
    manifest = tmp_path / "manifest.csv"
    with manifest.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerow({field: "0" for field in fields} | {"patch": "patch-a.npz", "split": "train"})
    result = validate_patch_manifest(manifest, patch_root)
    assert result["valid"]
    assert result["missing_files"] == []
