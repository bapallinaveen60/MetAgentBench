"""Deterministic baselines for packed precipitation labels."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np


TASK_NAMES = {
    "fourclass": ["stratiform", "deep_convective", "shallow_isolated", "shallow_non_isolated"],
    "stratconv": ["stratiform", "convective"],
    "rain": ["no_rain", "rain"],
}


def remap_labels(labels: np.ndarray, task: str, ignore_value: int = -99) -> np.ndarray:
    """Map packed labels to contiguous task classes and preserve ignored pixels."""
    if task not in TASK_NAMES:
        raise ValueError(f"Unknown task: {task}")
    mapped = np.full(labels.shape, ignore_value, dtype=np.int16)
    if task == "fourclass":
        for source, target in {1: 0, 3: 1, 4: 2, 5: 3}.items():
            mapped[labels == source] = target
    elif task == "stratconv":
        mapped[labels == 1] = 0
        mapped[labels >= 2] = 1
    else:
        mapped[labels == -1] = 0
        mapped[labels >= 1] = 1
    return mapped


def majority_baseline(train_labels: np.ndarray, test_labels: np.ndarray, task: str, ignore_value: int = -99) -> dict[str, Any]:
    """Fit a global train-label majority predictor and score it on test labels."""
    train_mapped = remap_labels(train_labels, task, ignore_value)
    test_mapped = remap_labels(test_labels, task, ignore_value)
    train_valid = train_mapped[train_mapped != ignore_value]
    test_valid = test_mapped[test_mapped != ignore_value]
    if train_valid.size == 0 or test_valid.size == 0:
        raise ValueError(f"No valid labels available for task {task}")
    class_count = len(TASK_NAMES[task])
    train_counts = np.bincount(train_valid, minlength=class_count)
    majority_class = int(np.argmax(train_counts))
    confusion = np.zeros((class_count, class_count), dtype=np.int64)
    for actual, count in zip(*np.unique(test_valid, return_counts=True)):
        confusion[int(actual), majority_class] = int(count)
    metrics = classification_metrics(confusion)
    return {
        "task": task,
        "class_names": TASK_NAMES[task],
        "train_valid_pixels": int(train_valid.size),
        "test_valid_pixels": int(test_valid.size),
        "train_class_counts": train_counts.tolist(),
        "majority_class_index": majority_class,
        "majority_class_name": TASK_NAMES[task][majority_class],
        "test_confusion_matrix": confusion.tolist(),
        "metrics": metrics,
    }


def classification_metrics(confusion: np.ndarray) -> dict[str, Any]:
    """Calculate accuracy, macro F1, per-class F1, and CSI from a confusion matrix."""
    true_positive = np.diag(confusion).astype(float)
    actual = confusion.sum(axis=1).astype(float)
    predicted = confusion.sum(axis=0).astype(float)
    precision = np.divide(true_positive, predicted, out=np.zeros_like(true_positive), where=predicted != 0)
    recall = np.divide(true_positive, actual, out=np.zeros_like(true_positive), where=actual != 0)
    f1 = np.divide(2 * precision * recall, precision + recall, out=np.zeros_like(true_positive), where=(precision + recall) != 0)
    csi_denominator = actual + predicted - true_positive
    csi = np.divide(true_positive, csi_denominator, out=np.zeros_like(true_positive), where=csi_denominator != 0)
    total = confusion.sum()
    return {
        "accuracy": float(true_positive.sum() / total) if total else 0.0,
        "macro_f1": float(f1.mean()) if f1.size else 0.0,
        "per_class_precision": precision.tolist(),
        "per_class_recall": recall.tolist(),
        "per_class_f1": f1.tolist(),
        "per_class_csi": csi.tolist(),
    }


def load_label_array(path: str | Path) -> np.ndarray:
    """Load only the precipitation-label array from a packed NPZ file."""
    with np.load(Path(path), allow_pickle=False) as archive:
        return archive["precip_type"]


def fit_centroids(features: np.ndarray, labels: np.ndarray, task: str, sample_limit: int = 300_000, ignore_value: int = -99) -> np.ndarray:
    """Fit one mean feature vector per class using a deterministic sample."""
    mapped = remap_labels(labels, task, ignore_value).reshape(-1)
    flat_features = features.reshape(-1, features.shape[-1])
    valid_indices = np.flatnonzero(mapped != ignore_value)
    if valid_indices.size == 0:
        raise ValueError(f"No valid training labels available for task {task}")
    stride = max(1, valid_indices.size // sample_limit)
    selected = valid_indices[::stride]
    class_count = len(TASK_NAMES[task])
    centroids = np.zeros((class_count, flat_features.shape[-1]), dtype=np.float64)
    for class_index in range(class_count):
        class_features = flat_features[selected[mapped[selected] == class_index]].astype(np.float32)
        if class_features.size == 0:
            raise ValueError(f"No samples for class {class_index} in task {task}")
        centroids[class_index] = class_features.mean(axis=0)
    return centroids


def predict_centroids(features: np.ndarray, centroids: np.ndarray, labels: np.ndarray, task: str, ignore_value: int = -99, chunk_size: int = 1_000_000) -> dict[str, Any]:
    """Predict by nearest centroid and score only valid test labels."""
    mapped = remap_labels(labels, task, ignore_value).reshape(-1)
    flat_features = features.reshape(-1, features.shape[-1])
    valid_indices = np.flatnonzero(mapped != ignore_value)
    class_count = len(TASK_NAMES[task])
    confusion = np.zeros((class_count, class_count), dtype=np.int64)
    for start in range(0, valid_indices.size, chunk_size):
        indices = valid_indices[start : start + chunk_size]
        chunk = flat_features[indices].astype(np.float32)
        distances = ((chunk[:, None, :] - centroids[None, :, :]) ** 2).sum(axis=2)
        predictions = np.argmin(distances, axis=1)
        np.add.at(confusion, (mapped[indices], predictions), 1)
    return {
        "test_valid_pixels": int(valid_indices.size),
        "test_confusion_matrix": confusion.tolist(),
        "metrics": classification_metrics(confusion),
    }


def nearest_centroid_baseline(train_features: np.ndarray, train_labels: np.ndarray, test_features: np.ndarray, test_labels: np.ndarray, task: str, sample_limit: int = 300_000) -> dict[str, Any]:
    """Fit and score a nearest-centroid baseline for one input representation."""
    centroids = fit_centroids(train_features, train_labels, task, sample_limit=sample_limit)
    result = predict_centroids(test_features, centroids, test_labels, task)
    result.update({
        "task": task,
        "class_names": TASK_NAMES[task],
        "centroids": centroids.tolist(),
        "training_sample_limit": sample_limit,
    })
    return result
