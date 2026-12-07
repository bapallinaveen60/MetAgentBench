"""Adapters and validation gates for the study's external data formats."""

from __future__ import annotations

import csv
import zipfile
from pathlib import Path
from typing import Any, Iterable

import numpy as np
from numpy.lib import format as np_format

try:
    import h5py
except ImportError:
    h5py = None


REQUIRED_MANIFEST_FIELDS = {
    "patch",
    "split",
    "scene",
    "frac_cloudy",
    "shift_median_km",
    "shift_p95_km",
    "frac_ignore",
    "labels_valid",
    "labels_ignored",
    "frac_tir1_changed_1K",
    "seconds",
}


def _npz_array_headers(path: Path) -> dict[str, dict[str, Any]]:
    headers: dict[str, dict[str, Any]] = {}
    with zipfile.ZipFile(path) as archive:
        for member in archive.infolist():
            if not member.filename.endswith(".npy"):
                continue
            with archive.open(member) as stream:
                version = np_format.read_magic(stream)
                header_readers = {
                    (1, 0): np_format.read_array_header_1_0,
                    (2, 0): np_format.read_array_header_2_0,
                    (3, 0): np_format.read_array_header_2_0,
                }
                shape, fortran_order, dtype = header_readers[version](stream)
            headers[Path(member.filename).stem] = {
                "shape": list(shape),
                "dtype": str(dtype),
                "fortran_order": bool(fortran_order),
            }
    return headers


def inspect_npz(path: str | Path, identifiers: Iterable[str] = ("scene", "patch")) -> dict[str, Any]:
    """Inspect an NPZ schema without loading large image or label arrays."""
    npz_path = Path(path)
    schema = _npz_array_headers(npz_path)
    identifier_values: dict[str, list[str]] = {}
    with np.load(npz_path, allow_pickle=False) as archive:
        for name in identifiers:
            if name in archive.files:
                values = archive[name]
                identifier_values[name] = sorted({normalize_identifier(value) for value in values})
    return {
        "path": str(npz_path),
        "bytes": npz_path.stat().st_size,
        "arrays": schema,
        "identifiers": identifier_values,
    }


def inspect_hdf5(path: str | Path) -> dict[str, Any]:
    """Inspect all dataset paths and schemas in one HDF5 product."""
    if h5py is None:
        raise RuntimeError("h5py is required for HDF5 inspection")
    h5_path = Path(path)
    datasets: dict[str, dict[str, Any]] = {}
    with h5py.File(h5_path, "r") as handle:
        def collect(name: str, item: Any) -> None:
            if isinstance(item, h5py.Dataset):
                datasets[name] = {"shape": list(item.shape), "dtype": str(item.dtype)}

        handle.visititems(collect)
    return {"path": str(h5_path), "bytes": h5_path.stat().st_size, "datasets": datasets}


def validate_paired_npz(train_path: str | Path, test_path: str | Path) -> dict[str, Any]:
    """Validate paired inputs and check identifiers across train and test."""
    train = inspect_npz(train_path)
    test = inspect_npz(test_path)
    errors: list[str] = []
    for name, metadata in {"train": train, "test": test}.items():
        arrays = metadata["arrays"]
        required = {"x_A", "x_B", "precip_type", "patch", "scene"}
        missing = sorted(required - arrays.keys())
        if missing:
            errors.append(f"{name} missing arrays: {missing}")
        elif arrays["x_A"]["shape"] != arrays["x_B"]["shape"]:
            errors.append(f"{name} x_A and x_B shapes differ")
        elif arrays["x_A"]["shape"][:3] != arrays["precip_type"]["shape"]:
            errors.append(f"{name} image and label dimensions differ")
        if "patch" in arrays and "scene" in arrays and arrays["patch"]["shape"] != arrays["scene"]["shape"]:
            errors.append(f"{name} patch and scene identifier lengths differ")
    train_scenes = set(train["identifiers"].get("scene", []))
    test_scenes = set(test["identifiers"].get("scene", []))
    train_patches = set(train["identifiers"].get("patch", []))
    test_patches = set(test["identifiers"].get("patch", []))
    scene_overlap = sorted(train_scenes & test_scenes)
    patch_overlap = sorted(train_patches & test_patches)
    if scene_overlap:
        errors.append(f"train/test scene overlap: {len(scene_overlap)}")
    if patch_overlap:
        errors.append(f"train/test patch overlap: {len(patch_overlap)}")
    return {
        "train": train,
        "test": test,
        "scene_overlap": scene_overlap,
        "patch_overlap": patch_overlap,
        "errors": errors,
        "valid": not errors,
    }


def validate_patch_manifest(path: str | Path, patch_root: str | Path | None = None) -> dict[str, Any]:
    """Validate corrected-patch manifest fields and optionally referenced files."""
    manifest_path = Path(path)
    with manifest_path.open("r", encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    fields = set(rows[0]) if rows else set()
    errors = [f"missing manifest fields: {sorted(REQUIRED_MANIFEST_FIELDS - fields)}"] if not REQUIRED_MANIFEST_FIELDS <= fields else []
    missing_files: list[str] = []
    if patch_root is not None:
        root = Path(patch_root)
        missing_files = [
            row["patch"]
            for row in rows
            if not (root / row.get("split", "") / row["patch"]).exists()
            and not (root / row["patch"]).exists()
        ]
        if missing_files:
            errors.append(f"missing referenced patch files: {len(missing_files)}")
    return {
        "path": str(manifest_path),
        "row_count": len(rows),
        "fields": sorted(fields),
        "split_counts": {split: sum(row.get("split") == split for row in rows) for split in sorted({row.get("split", "") for row in rows})},
        "missing_files": missing_files,
        "errors": errors,
        "valid": not errors,
    }


def normalize_identifier(value: Any) -> str:
    """Normalize bytes and scalar identifiers for set comparison."""
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return str(value)
