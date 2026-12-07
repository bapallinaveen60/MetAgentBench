from pathlib import Path

from metagentbench.registry import load_tasks


ROOT = Path(__file__).parents[1]


def test_registry_has_25_tasks_and_five_families():
    tasks = load_tasks(ROOT / "benchmark" / "tasks.yaml")
    assert len(tasks) == 25
    counts = {}
    for task in tasks:
        counts[task["family"]] = counts.get(task["family"], 0) + 1
    assert set(counts) == {
        "dataset_discovery",
        "preprocessing",
        "data_fusion",
        "scientific_analysis",
        "scientific_verification",
    }
    assert set(counts.values()) == {5}


def test_registry_keeps_ground_truth_unresolved():
    tasks = load_tasks(ROOT / "benchmark" / "tasks.yaml")
    assert all(task["ground_truth_status"] == "pending" for task in tasks)
