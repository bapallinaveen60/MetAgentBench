from pathlib import Path

import yaml


ROOT = Path(__file__).parents[1]


def test_pilot_has_one_instance_per_family():
    with (ROOT / "benchmark" / "pilot_instances.yaml").open(encoding="utf-8") as stream:
        document = yaml.safe_load(stream)
    instances = document["instances"]
    assert len(instances) == 5
    assert {instance["task_id"] for instance in instances} == {"DD-01", "PP-02", "DF-01", "SA-02", "SV-03"}
    assert all(instance["ground_truth_status"] == "pending" for instance in instances)


def test_pilot_instances_have_artifact_and_review_contracts():
    with (ROOT / "benchmark" / "pilot_instances.yaml").open(encoding="utf-8") as stream:
        instances = yaml.safe_load(stream)["instances"]
    for instance in instances:
        assert instance["input_files"]
        assert instance["required_artifacts"]
        assert instance["automated_checks"]
        assert instance["review_checks"]
