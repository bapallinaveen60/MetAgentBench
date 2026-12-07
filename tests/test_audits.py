import csv
from pathlib import Path

import numpy as np

from metagentbench.audits import audit_geographic_leakage, buffered_test_mask, parse_scene_metadata, verify_paired_representations


def _write_packed_npz(path: Path, x_a: np.ndarray, x_b: np.ndarray, labels: np.ndarray, scenes: list[str], patches: list[str]) -> None:
    np.savez(
        path,
        x_A=x_a.astype(np.float16),
        x_B=x_b.astype(np.float16),
        precip_type=labels.astype(np.int8),
        scene=np.asarray(scenes),
        patch=np.asarray(patches),
    )


def _write_bt_patch(path: Path, bt: np.ndarray, labels: np.ndarray, sw_lat: float, sw_lon: float, ne_lat: float, ne_lon: float) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez(
        path,
        bt=bt.astype(np.float32),
        precip_type=labels.astype(np.int32),
        sw_lat=np.float64(sw_lat),
        sw_lon=np.float64(sw_lon),
        ne_lat=np.float64(ne_lat),
        ne_lon=np.float64(ne_lon),
    )


def _write_corrected_patch(path: Path, bt: np.ndarray, ignore: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez(path, bt=bt.astype(np.float32), ignore=ignore.astype(bool))


def test_parse_scene_metadata_extracts_orbit_and_insat_utc():
    meta = parse_scene_metadata(
        "matched_data_2A.GPM.Ku.V9-20230112.20230831-S042458-E055728.054007.V07B_3RIMG_31AUG2023_0445_L1C_SGP_V01R00"
    )
    assert meta["parsed"] is True
    assert meta["gpm_orbit"] == "054007"
    assert meta["insat_date"] == "2023-08-31"
    assert meta["insat_utc"] == "2023-08-31T04:45:00+00:00"


def test_audit_geographic_leakage_flags_spatiotemporal_near_duplicates(tmp_path: Path):
    s_tr = "matched_data_2A.GPM.Ku.V9-20230112.20230831-S042458-E055728.054007.V07B_3RIMG_31AUG2023_0445_L1C_SGP_V01R00"
    s_te = "matched_data_2A.GPM.Ku.V9-20230112.20230901-S033241-E050511.054022.V07B_3RIMG_01SEP2023_0345_L1C_SGP_V01R00"
    p_tr = f"{s_tr}_patch_0.npz"
    p_te = f"{s_te}_patch_1.npz"

    xa = np.zeros((1, 4, 4, 4), dtype=np.float16)
    xb = np.ones((1, 4, 4, 4), dtype=np.float16) * np.float16(0.5)
    y = np.ones((1, 4, 4), dtype=np.int8)
    _write_packed_npz(tmp_path / "train.npz", xa, xb, y, [s_tr], [p_tr])
    _write_packed_npz(tmp_path / "test.npz", xa, xb, y, [s_te], [p_te])

    bt_root = tmp_path / "BT_patches"
    bt_arr = np.full((4, 4, 4), 240.0, dtype=np.float32)
    _write_bt_patch(bt_root / "final_patches_train" / p_tr, bt_arr, y[0], 10.0, 75.0, 11.0, 76.0)
    _write_bt_patch(bt_root / "final_patches_test" / p_te, bt_arr, y[0], 10.0, 75.0, 11.0, 76.0)

    flagged = audit_geographic_leakage(tmp_path / "train.npz", tmp_path / "test.npz", bt_patches_root=bt_root)
    assert flagged["valid"] is False
    assert flagged["overlap_checks"]["near_time_scene_pair_count"] == 1
    assert flagged["geospatial_checks"]["spatiotemporal_near_duplicate_count"] == 1

    # Far-apart patches (>100 km) with 23h gap do not trigger spatiotemporal near-duplicate count
    _write_bt_patch(bt_root / "final_patches_test" / p_te, bt_arr, y[0], 25.0, 85.0, 26.0, 86.0)
    clean = audit_geographic_leakage(tmp_path / "train.npz", tmp_path / "test.npz", bt_patches_root=bt_root)
    assert clean["valid"] is True
    assert clean["geospatial_checks"]["spatiotemporal_near_duplicate_count"] == 0


def test_verify_paired_representations_checks_normalization_and_mask_parity(tmp_path: Path):
    bt_a = np.full((4, 4, 4), 210.0, dtype=np.float32)
    bt_b = bt_a.copy()
    bt_b[:, 0, 0] = 240.0
    raw_y = np.ones((4, 4), dtype=np.int32)
    ignore = np.zeros((4, 4), dtype=bool)
    ignore[3, 3] = True

    xa = np.transpose(np.clip((bt_a - 180.0) / 150.0, 0.0, 1.0).astype(np.float16), (1, 2, 0))[None, ...]
    xb = np.transpose(np.clip((bt_b - 180.0) / 150.0, 0.0, 1.0).astype(np.float16), (1, 2, 0))[None, ...]
    packed_y = raw_y.astype(np.int8).copy()
    packed_y[ignore] = -99
    packed_y = packed_y[None, ...]

    _write_packed_npz(tmp_path / "train.npz", xa, xb, packed_y, ["s1"], ["p1.npz"])
    _write_packed_npz(tmp_path / "test.npz", xa, xb, packed_y, ["s2"], ["p2.npz"])

    bt_root = tmp_path / "BT_patches"
    corr_root = tmp_path / "corrected"
    _write_bt_patch(bt_root / "final_patches_train" / "p1.npz", bt_a, raw_y, 10.0, 75.0, 11.0, 76.0)
    _write_bt_patch(bt_root / "final_patches_test" / "p2.npz", bt_a, raw_y, 10.0, 75.0, 11.0, 76.0)
    _write_corrected_patch(corr_root / "train" / "p1.npz", bt_b, ignore)
    _write_corrected_patch(corr_root / "test" / "p2.npz", bt_b, ignore)

    manifest = corr_root / "manifest.csv"
    with manifest.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["patch", "split", "labels_valid", "labels_ignored"])
        w.writeheader()
        w.writerow({"patch": "p1.npz", "split": "train", "labels_valid": "16", "labels_ignored": "1"})
        w.writerow({"patch": "p2.npz", "split": "test", "labels_valid": "16", "labels_ignored": "1"})

    report = verify_paired_representations(
        tmp_path / "train.npz", tmp_path / "test.npz",
        bt_patches_root=bt_root, corrected_root=corr_root, manifest_path=manifest, sample_count=5,
    )
    assert report["valid"] is True
    assert report["source_transformation_check"]["valid"] is True
    assert report["manifest_reconciliation"]["counts_reconcile"] is True

    # Identical x_A and x_B must fail distinctness check
    _write_packed_npz(tmp_path / "test.npz", xa, xa, packed_y, ["s2"], ["p2.npz"])
    identical = verify_paired_representations(tmp_path / "train.npz", tmp_path / "test.npz")
    assert identical["valid"] is False


def test_buffered_test_mask_excludes_boundary_scenes_within_72h(tmp_path: Path):
    s_tr = "matched_data_2A.GPM.Ku.V9-20230112.20230831-S042458-E055728.054007.V07B_3RIMG_31AUG2023_0445_L1C_SGP_V01R00"
    s_te_near = "matched_data_2A.GPM.Ku.V9-20230112.20230901-S033241-E050511.054022.V07B_3RIMG_01SEP2023_0345_L1C_SGP_V01R00"
    s_te_far = "matched_data_2A.GPM.Ku.V9-20230112.20230910-S033241-E050511.054100.V07B_3RIMG_10SEP2023_0345_L1C_SGP_V01R00"

    xa = np.zeros((1, 4, 4, 4), dtype=np.float16)
    xb = np.ones((1, 4, 4, 4), dtype=np.float16) * np.float16(0.5)
    y = np.ones((1, 4, 4), dtype=np.int8)
    _write_packed_npz(tmp_path / "train.npz", xa, xb, y, [s_tr], ["p_tr.npz"])
    _write_packed_npz(
        tmp_path / "test.npz",
        np.concatenate([xa, xa]),
        np.concatenate([xb, xb]),
        np.concatenate([y, y]),
        [s_te_near, s_te_far],
        ["p1.npz", "p2.npz"],
    )
    buf = buffered_test_mask(tmp_path / "train.npz", tmp_path / "test.npz", min_gap_hours=72.0)
    assert buf["retained_test_patches"] == 1
    assert buf["excluded_test_patches"] == 1
    assert buf["excluded_test_scenes"] == [s_te_near]
    assert buf["keep_mask"].tolist() == [False, True]
