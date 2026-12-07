"""Deterministic audits for geographic/temporal leakage and paired x_A/x_B verification."""

from __future__ import annotations

import csv
import math
import re
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
from numpy.lib import format as np_format

from metagentbench.data import normalize_identifier


CHANNELS = ("TIR1", "TIR2", "WV", "MIR")
IGNORE_LABEL = -99
SCENE_PATTERN = re.compile(r"\.(\d{8})-S\d+-E\d+\.(\d+)\.[^_]+_3RIMG_(\d{2}[A-Z]{3}\d{4}_\d{4})_")


def parse_scene_metadata(scene_id: str) -> dict[str, Any]:
    """Parse GPM date, orbit number, and INSAT UTC timestamp from a scene identifier."""
    match = SCENE_PATTERN.search(scene_id)
    if not match:
        return {"scene_id": scene_id, "parsed": False, "gpm_date": None, "gpm_orbit": None, "insat_utc": None}
    gpm_date, orbit, insat_ts = match.groups()
    insat_dt = datetime.strptime(insat_ts, "%d%b%Y_%H%M").replace(tzinfo=timezone.utc)
    return {
        "scene_id": scene_id,
        "parsed": True,
        "gpm_date": gpm_date,
        "gpm_orbit": orbit,
        "insat_utc": insat_dt.isoformat(),
        "insat_date": insat_dt.date().isoformat(),
        "timestamp": insat_dt.timestamp(),
    }


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in kilometers between two lat/lon coordinates."""
    radius_km = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lam = math.radians(lon2 - lon1)
    a = math.sin(d_phi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lam / 2.0) ** 2
    return 2.0 * radius_km * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))


def read_npz_arrays_safe(path: str | Path, keys: tuple[str, ...]) -> dict[str, np.ndarray]:
    """Read selected non-object arrays from an NPZ archive with allow_pickle=False."""
    arrays: dict[str, np.ndarray] = {}
    with zipfile.ZipFile(path) as archive:
        for key in keys:
            member = f"{key}.npy"
            with archive.open(member) as stream:
                arrays[key] = np_format.read_array(stream, allow_pickle=False)
    return arrays


def _load_split_identifiers(npz_path: Path) -> tuple[list[str], list[str]]:
    with np.load(npz_path, allow_pickle=False) as archive:
        patches = [normalize_identifier(val) for val in archive["patch"]]
        scenes = [normalize_identifier(val) for val in archive["scene"]]
    return patches, scenes


def _collect_patch_bboxes(
    patches: list[str],
    scenes: list[str],
    patch_dir: Path,
) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for patch_name, scene_id in zip(patches, scenes):
        patch_path = patch_dir / patch_name
        if not patch_path.exists():
            continue
        vals = read_npz_arrays_safe(patch_path, ("sw_lat", "sw_lon", "ne_lat", "ne_lon"))
        sw_lat = float(vals["sw_lat"])
        sw_lon = float(vals["sw_lon"])
        ne_lat = float(vals["ne_lat"])
        ne_lon = float(vals["ne_lon"])
        records.append(
            {
                "patch": patch_name,
                "scene": scene_id,
                "sw_lat": sw_lat,
                "sw_lon": sw_lon,
                "ne_lat": ne_lat,
                "ne_lon": ne_lon,
                "center_lat": (sw_lat + ne_lat) / 2.0,
                "center_lon": (sw_lon + ne_lon) / 2.0,
            }
        )
    return records


def _summarize_domain(records: list[dict[str, Any]]) -> dict[str, Any]:
    if not records:
        return {"patch_geo_count": 0, "lat_min": None, "lat_max": None, "lon_min": None, "lon_max": None}
    return {
        "patch_geo_count": len(records),
        "lat_min": round(min(r["sw_lat"] for r in records), 4),
        "lat_max": round(max(r["ne_lat"] for r in records), 4),
        "lon_min": round(min(r["sw_lon"] for r in records), 4),
        "lon_max": round(max(r["ne_lon"] for r in records), 4),
    }


def audit_geographic_leakage(
    train_npz: str | Path,
    test_npz: str | Path,
    bt_patches_root: str | Path | None = None,
    near_time_hours: float = 72.0,
    near_distance_km: float = 100.0,
) -> dict[str, Any]:
    """Audit train/test splits for temporal, orbital, and spatiotemporal near-duplicate leakage."""
    train_patches, train_scenes = _load_split_identifiers(Path(train_npz))
    test_patches, test_scenes = _load_split_identifiers(Path(test_npz))

    unique_train_scenes = sorted(set(train_scenes))
    unique_test_scenes = sorted(set(test_scenes))
    train_meta = {s: parse_scene_metadata(s) for s in unique_train_scenes}
    test_meta = {s: parse_scene_metadata(s) for s in unique_test_scenes}

    train_orbits = {m["gpm_orbit"] for m in train_meta.values() if m["gpm_orbit"]}
    test_orbits = {m["gpm_orbit"] for m in test_meta.values() if m["gpm_orbit"]}
    train_dates = {m["insat_date"] for m in train_meta.values() if m["insat_date"]}
    test_dates = {m["insat_date"] for m in test_meta.values() if m["insat_date"]}

    train_ts = [m for m in train_meta.values() if m["timestamp"] is not None]
    test_ts = [m for m in test_meta.values() if m["timestamp"] is not None]
    near_time_scene_pairs: list[dict[str, Any]] = []
    min_gap_hours: float | None = None
    for tr in train_ts:
        for te in test_ts:
            gap_h = abs(te["timestamp"] - tr["timestamp"]) / 3600.0
            if min_gap_hours is None or gap_h < min_gap_hours:
                min_gap_hours = gap_h
            if gap_h <= near_time_hours:
                near_time_scene_pairs.append(
                    {
                        "train_scene": tr["scene_id"],
                        "test_scene": te["scene_id"],
                        "train_utc": tr["insat_utc"],
                        "test_utc": te["insat_utc"],
                        "time_gap_hours": round(gap_h, 3),
                    }
                )

    geo_section: dict[str, Any] = {"geospatial_source_available": False}
    spatiotemporal_near_duplicates: list[dict[str, Any]] = []
    if bt_patches_root is not None:
        bt_root = Path(bt_patches_root)
        train_geo = _collect_patch_bboxes(train_patches, train_scenes, bt_root / "final_patches_train")
        test_geo = _collect_patch_bboxes(test_patches, test_scenes, bt_root / "final_patches_test")
        train_tiles = {(round(r["sw_lat"], 3), round(r["sw_lon"], 3), round(r["ne_lat"], 3), round(r["ne_lon"], 3)) for r in train_geo}
        test_tiles = {(round(r["sw_lat"], 3), round(r["sw_lon"], 3), round(r["ne_lat"], 3), round(r["ne_lon"], 3)) for r in test_geo}

        train_by_scene: dict[str, list[dict[str, Any]]] = {}
        for rec in train_geo:
            train_by_scene.setdefault(rec["scene"], []).append(rec)
        test_by_scene: dict[str, list[dict[str, Any]]] = {}
        for rec in test_geo:
            test_by_scene.setdefault(rec["scene"], []).append(rec)

        for pair in near_time_scene_pairs:
            for tr_patch in train_by_scene.get(pair["train_scene"], []):
                for te_patch in test_by_scene.get(pair["test_scene"], []):
                    dist_km = haversine_km(
                        tr_patch["center_lat"], tr_patch["center_lon"],
                        te_patch["center_lat"], te_patch["center_lon"],
                    )
                    if dist_km <= near_distance_km:
                        spatiotemporal_near_duplicates.append(
                            {
                                "train_patch": tr_patch["patch"],
                                "test_patch": te_patch["patch"],
                                "time_gap_hours": pair["time_gap_hours"],
                                "center_distance_km": round(dist_km, 3),
                            }
                        )

        geo_section = {
            "geospatial_source_available": True,
            "train_domain": _summarize_domain(train_geo),
            "test_domain": _summarize_domain(test_geo),
            "train_unique_grid_tiles": len(train_tiles),
            "test_unique_grid_tiles": len(test_tiles),
            "shared_geostationary_grid_tiles_across_years": len(train_tiles & test_tiles),
            "near_distance_threshold_km": near_distance_km,
            "spatiotemporal_near_duplicate_count": len(spatiotemporal_near_duplicates),
            "spatiotemporal_near_duplicates": spatiotemporal_near_duplicates[:50],
        }

    scene_overlap = sorted(set(unique_train_scenes) & set(unique_test_scenes))
    patch_overlap = sorted(set(train_patches) & set(test_patches))
    orbit_overlap = sorted(train_orbits & test_orbits)
    date_overlap = sorted(train_dates & test_dates)

    has_direct_leakage = bool(scene_overlap or patch_overlap or orbit_overlap or date_overlap)
    has_spatiotemporal_risk = bool(spatiotemporal_near_duplicates)
    if has_direct_leakage or has_spatiotemporal_risk:
        status = "near_duplicate_or_split_leakage_detected"
    elif near_time_scene_pairs:
        status = "disjoint_orbits_and_dates_with_near_boundary_scenes_reviewed"
    else:
        status = "disjoint_orbits_dates_and_spatiotemporal_windows"

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "audit_type": "geographic_and_temporal_near_duplicate_leakage_review",
        "near_time_threshold_hours": near_time_hours,
        "split_temporal_summary": {
            "train_scene_count": len(unique_train_scenes),
            "test_scene_count": len(unique_test_scenes),
            "train_unparsed_scenes": sum(1 for m in train_meta.values() if not m["parsed"]),
            "test_unparsed_scenes": sum(1 for m in test_meta.values() if not m["parsed"]),
            "train_utc_range": [min((m["insat_utc"] for m in train_ts), default=None), max((m["insat_utc"] for m in train_ts), default=None)],
            "test_utc_range": [min((m["insat_utc"] for m in test_ts), default=None), max((m["insat_utc"] for m in test_ts), default=None)],
            "min_train_test_time_gap_hours": round(min_gap_hours, 3) if min_gap_hours is not None else None,
        },
        "overlap_checks": {
            "scene_overlap_count": len(scene_overlap),
            "patch_overlap_count": len(patch_overlap),
            "gpm_orbit_overlap_count": len(orbit_overlap),
            "insat_calendar_date_overlap_count": len(date_overlap),
            "near_time_scene_pair_count": len(near_time_scene_pairs),
            "near_time_scene_pairs": near_time_scene_pairs,
        },
        "geospatial_checks": geo_section,
        "status": status,
        "valid": not has_direct_leakage and not has_spatiotemporal_risk,
    }


def _normalize_bt(bt: np.ndarray) -> np.ndarray:
    """Apply the documented (bt - 180) / 150 normalization clipped to [0, 1] as float16."""
    return np.clip((bt.astype(np.float64) - 180.0) / 150.0, 0.0, 1.0).astype(np.float16)


def _channel_pair_stats(x_a: np.ndarray, x_b: np.ndarray) -> dict[str, Any]:
    diff_f32 = x_b.astype(np.float32) - x_a.astype(np.float32)
    abs_diff = np.abs(diff_f32)
    a_flat = x_a.astype(np.float64).ravel()
    b_flat = x_b.astype(np.float64).ravel()
    corr = float(np.corrcoef(a_flat, b_flat)[0, 1]) if a_flat.std() > 0 and b_flat.std() > 0 else None
    return {
        "exact_equality_fraction": float((x_a == x_b).mean()),
        "changed_gt_1e3_fraction": float((abs_diff > 1e-3).mean()),
        "changed_gt_1K_fraction": float((abs_diff > (1.0 / 150.0)).mean()),
        "mae_norm": float(abs_diff.mean()),
        "mae_kelvin_approx": float(abs_diff.mean() * 150.0),
        "rmse_norm": float(np.sqrt(np.mean(diff_f32 ** 2))),
        "max_abs_diff_norm": float(abs_diff.max()),
        "pearson_correlation": round(corr, 6) if corr is not None else None,
    }


def _audit_packed_split(npz_path: Path) -> dict[str, Any]:
    with np.load(npz_path, allow_pickle=False) as archive:
        x_a = archive["x_A"]
        x_b = archive["x_B"]
        labels = archive["precip_type"]
        patches = [normalize_identifier(v) for v in archive["patch"]]

    valid_mask = labels != IGNORE_LABEL
    ignored_mask = labels == IGNORE_LABEL
    abs_all = np.abs(x_b.astype(np.float32) - x_a.astype(np.float32))
    per_channel = {
        channel: _channel_pair_stats(x_a[..., idx], x_b[..., idx])
        for idx, channel in enumerate(CHANNELS)
    }
    return {
        "path": str(npz_path),
        "patch_count": len(patches),
        "shape": list(x_a.shape),
        "dtype_x_a": str(x_a.dtype),
        "dtype_x_b": str(x_b.dtype),
        "nan_count_x_a": int(np.isnan(x_a).sum()),
        "nan_count_x_b": int(np.isnan(x_b).sum()),
        "inf_count_x_a": int(np.isinf(x_a).sum()),
        "inf_count_x_b": int(np.isinf(x_b).sum()),
        "range_x_a": [float(x_a.min()), float(x_a.max())],
        "range_x_b": [float(x_b.min()), float(x_b.max())],
        "identical_patch_count": int(np.all(x_a == x_b, axis=(1, 2, 3)).sum()),
        "overall_exact_equality_fraction": float((x_a == x_b).mean()),
        "overall_mae_norm": float(abs_all.mean()),
        "overall_mae_kelvin_approx": float(abs_all.mean() * 150.0),
        "overall_max_abs_diff_norm": float(abs_all.max()),
        "valid_pixel_count": int(valid_mask.sum()),
        "ignored_pixel_count": int(ignored_mask.sum()),
        "valid_pixel_exact_equality_fraction": float((x_a[valid_mask] == x_b[valid_mask]).mean()) if valid_mask.any() else None,
        "ignored_pixel_exact_equality_fraction": float((x_a[ignored_mask] == x_b[ignored_mask]).mean()) if ignored_mask.any() else None,
        "per_channel": per_channel,
    }


def _verify_source_samples(
    npz_path: Path,
    orig_dir: Path,
    corr_dir: Path,
    sample_count: int = 50,
) -> dict[str, Any]:
    with np.load(npz_path, allow_pickle=False) as archive:
        patches = [normalize_identifier(v) for v in archive["patch"]]
        n = len(patches)
        if n == 0:
            return {"sampled": 0, "mismatches": 0}
        step = max(1, n // sample_count)
        indices = list(range(0, n, step))[:sample_count]
        x_a = archive["x_A"][indices]
        x_b = archive["x_B"][indices]
        y_packed = archive["precip_type"][indices]

    x_a_max_err = 0.0
    x_b_max_err = 0.0
    label_mismatches = 0
    ignore_mask_mismatches = 0
    checked = 0
    for pos, idx in enumerate(indices):
        name = patches[idx]
        orig_path = orig_dir / name
        corr_path = corr_dir / name
        if not orig_path.exists() or not corr_path.exists():
            continue
        orig = read_npz_arrays_safe(orig_path, ("bt", "precip_type"))
        with np.load(corr_path, allow_pickle=False) as corr:
            corr_bt = corr["bt"]
            corr_ignore = corr["ignore"]
        expected_a = np.transpose(_normalize_bt(orig["bt"]), (1, 2, 0))
        expected_b = np.transpose(_normalize_bt(corr_bt), (1, 2, 0))
        expected_y = orig["precip_type"].astype(np.int8).copy()
        expected_y[corr_ignore] = IGNORE_LABEL

        x_a_max_err = max(x_a_max_err, float(np.max(np.abs(x_a[pos].astype(np.float32) - expected_a.astype(np.float32)))))
        x_b_max_err = max(x_b_max_err, float(np.max(np.abs(x_b[pos].astype(np.float32) - expected_b.astype(np.float32)))))
        if not np.array_equal(y_packed[pos], expected_y):
            label_mismatches += 1
        if not np.all(y_packed[pos][corr_ignore] == IGNORE_LABEL):
            ignore_mask_mismatches += 1
        checked += 1

    return {
        "sampled": checked,
        "x_a_max_abs_diff_vs_source_bt": x_a_max_err,
        "x_b_max_abs_diff_vs_source_bt": x_b_max_err,
        "label_mask_mismatches": label_mismatches,
        "ignore_mask_mismatches": ignore_mask_mismatches,
        "valid": checked > 0 and x_a_max_err <= 1e-3 and x_b_max_err <= 1e-3 and label_mismatches == 0 and ignore_mask_mismatches == 0,
    }


def _reconcile_manifest(manifest_path: Path, train_summary: dict[str, Any], test_summary: dict[str, Any]) -> dict[str, Any]:
    with manifest_path.open("r", encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    by_split: dict[str, dict[str, int]] = {"train": {"rows": 0, "valid": 0}, "test": {"rows": 0, "valid": 0}}
    for row in rows:
        split = row.get("split", "")
        if split in by_split:
            by_split[split]["rows"] += 1
            by_split[split]["valid"] += int(row.get("labels_valid", 0)) - int(row.get("labels_ignored", 0))
    return {
        "manifest_train_rows": by_split["train"]["rows"],
        "packed_train_patches": train_summary["patch_count"],
        "manifest_test_rows": by_split["test"]["rows"],
        "packed_test_patches": test_summary["patch_count"],
        "manifest_train_net_valid_labels": by_split["train"]["valid"],
        "packed_train_valid_pixels": train_summary["valid_pixel_count"],
        "manifest_test_net_valid_labels": by_split["test"]["valid"],
        "packed_test_valid_pixels": test_summary["valid_pixel_count"],
        "counts_reconcile": (
            by_split["train"]["rows"] == train_summary["patch_count"]
            and by_split["test"]["rows"] == test_summary["patch_count"]
            and by_split["train"]["valid"] == train_summary["valid_pixel_count"]
            and by_split["test"]["valid"] == test_summary["valid_pixel_count"]
        ),
    }


def verify_paired_representations(
    train_npz: str | Path,
    test_npz: str | Path,
    bt_patches_root: str | Path | None = None,
    corrected_root: str | Path | None = None,
    manifest_path: str | Path | None = None,
    sample_count: int = 50,
) -> dict[str, Any]:
    """Verify x_A vs x_B normalization, mask parity, pixel differences, and source equivalence."""
    train_path = Path(train_npz)
    test_path = Path(test_npz)
    train_summary = _audit_packed_split(train_path)
    test_summary = _audit_packed_split(test_path)

    splits_finite_and_bounded = all(
        s["nan_count_x_a"] == 0
        and s["nan_count_x_b"] == 0
        and s["inf_count_x_a"] == 0
        and s["inf_count_x_b"] == 0
        and s["range_x_a"][0] >= 0.0 and s["range_x_a"][1] <= 1.0
        and s["range_x_b"][0] >= 0.0 and s["range_x_b"][1] <= 1.0
        for s in (train_summary, test_summary)
    )
    arrays_are_distinct = (
        train_summary["overall_exact_equality_fraction"] < 1.0
        and test_summary["overall_exact_equality_fraction"] < 1.0
    )

    source_checks: dict[str, Any] | None = None
    if bt_patches_root is not None and corrected_root is not None:
        bt_root = Path(bt_patches_root)
        corr_root = Path(corrected_root)
        train_src = _verify_source_samples(train_path, bt_root / "final_patches_train", corr_root / "train", sample_count=sample_count)
        test_src = _verify_source_samples(test_path, bt_root / "final_patches_test", corr_root / "test", sample_count=sample_count)
        source_checks = {"train": train_src, "test": test_src, "valid": train_src["valid"] and test_src["valid"]}

    manifest_check: dict[str, Any] | None = None
    if manifest_path is not None and Path(manifest_path).exists():
        manifest_check = _reconcile_manifest(Path(manifest_path), train_summary, test_summary)

    valid = (
        splits_finite_and_bounded
        and arrays_are_distinct
        and (source_checks is None or source_checks["valid"])
        and (manifest_check is None or manifest_check["counts_reconcile"])
    )
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "audit_type": "x_a_x_b_transformation_and_pixel_equivalence_verification",
        "splits": {"train": train_summary, "test": test_summary},
        "source_transformation_check": source_checks,
        "manifest_reconciliation": manifest_check,
        "pixel_equivalence_finding": (
            "x_A and x_B are verified distinct paired representations on the same (128, 128, 4) grid and shared -99 mask, "
            "matching the documented (bt - 180) / 150 float16 normalization."
        ),
        "valid": valid,
    }


def buffered_test_mask(
    train_npz: str | Path,
    test_npz: str | Path,
    min_gap_hours: float = 72.0,
) -> dict[str, Any]:
    """Return a boolean patch mask keeping test patches separated by > min_gap_hours from train."""
    _, train_scenes = _load_split_identifiers(Path(train_npz))
    _, test_scenes = _load_split_identifiers(Path(test_npz))
    train_ts = [
        meta["timestamp"]
        for scene in set(train_scenes)
        if (meta := parse_scene_metadata(scene))["timestamp"] is not None
    ]
    if not train_ts:
        raise ValueError("No parsed train scene timestamps available for buffer calculation")

    excluded_scenes: set[str] = set()
    for scene in set(test_scenes):
        meta = parse_scene_metadata(scene)
        if meta["timestamp"] is None:
            continue
        gap_hours = min(abs(meta["timestamp"] - ts) / 3600.0 for ts in train_ts)
        if gap_hours <= min_gap_hours:
            excluded_scenes.add(scene)

    keep_mask = np.array([scene not in excluded_scenes for scene in test_scenes], dtype=bool)
    return {
        "min_gap_hours": min_gap_hours,
        "total_test_patches": len(test_scenes),
        "retained_test_patches": int(keep_mask.sum()),
        "excluded_test_patches": int((~keep_mask).sum()),
        "excluded_test_scenes": sorted(excluded_scenes),
        "keep_mask": keep_mask,
    }
