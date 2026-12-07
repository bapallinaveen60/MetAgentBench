import numpy as np

from metagentbench.baselines import classification_metrics, majority_baseline, nearest_centroid_baseline, remap_labels


def test_remap_labels_keeps_only_task_classes():
    labels = np.asarray([[-99, -1, 1, 3, 4, 5]])
    mapped = remap_labels(labels, "fourclass")
    assert mapped.tolist() == [[-99, -99, 0, 1, 2, 3]]


def test_majority_baseline_scores_global_class():
    train = np.asarray([[-1, -1, 1, 1, 1]])
    test = np.asarray([[-1, 1, 1, -99]])
    result = majority_baseline(train, test, "rain")
    assert result["majority_class_name"] == "rain"
    assert result["metrics"]["accuracy"] == 2 / 3


def test_classification_metrics_from_confusion_matrix():
    result = classification_metrics(np.asarray([[2, 0], [1, 1]]))
    assert result["accuracy"] == 0.75
    assert result["per_class_csi"] == [2 / 3, 0.5]


def test_nearest_centroid_baseline_scores_input_features():
    train_features = np.asarray([[[[0.0]], [[0.1]]], [[[1.0]], [[1.1]]]])
    test_features = np.asarray([[[[0.05]], [[1.05]]]])
    train_labels = np.asarray([[[1], [1]], [[-1], [-1]]])
    test_labels = np.asarray([[[1], [-1]]])
    result = nearest_centroid_baseline(train_features, train_labels, test_features, test_labels, "rain")
    assert result["metrics"]["accuracy"] == 1.0
