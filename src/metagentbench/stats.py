"""Inferential comparison protocol (paired bootstrap CIs and Holm-Bonferroni)."""

from __future__ import annotations

import random
from typing import Any


PRIMARY_WORKFLOW_METRICS = (
    "artifact_completeness",
    "provenance_completeness",
    "evidence_quality",
    "reproducibility",
    "limitation_quality",
)


def paired_bootstrap_ci(
    values_a: list[float],
    values_b: list[float],
    resamples: int = 1000,
    seed: int = 42,
    alpha: float = 0.05,
) -> dict[str, Any]:
    """Compute paired nonparametric percentile bootstrap CI for mean(B - A)."""
    if len(values_a) != len(values_b) or not values_a:
        raise ValueError("Paired bootstrap requires equal, non-empty value lists")
    diffs = [float(b) - float(a) for a, b in zip(values_a, values_b)]
    n = len(diffs)
    observed = sum(diffs) / n
    rng = random.Random(seed)
    boot_means = sorted(
        sum(diffs[rng.randrange(n)] for _ in range(n)) / n
        for _ in range(resamples)
    )
    low_idx = max(0, min(resamples - 1, int((alpha / 2.0) * resamples)))
    high_idx = max(0, min(resamples - 1, int((1.0 - alpha / 2.0) * resamples)))
    return {
        "n": n,
        "resamples": resamples,
        "seed": seed,
        "mean_a": round(sum(values_a) / n, 4),
        "mean_b": round(sum(values_b) / n, 4),
        "mean_diff_b_minus_a": round(observed, 4),
        "ci_percentile_95": [round(boot_means[low_idx], 4), round(boot_means[high_idx], 4)],
    }


def paired_sign_flip_p_value(
    values_a: list[float],
    values_b: list[float],
    resamples: int = 10000,
    seed: int = 42,
) -> float:
    """Two-sided paired randomization test by sign-flipping task-level differences."""
    if len(values_a) != len(values_b) or not values_a:
        raise ValueError("Paired permutation test requires equal, non-empty value lists")
    diffs = [float(b) - float(a) for a, b in zip(values_a, values_b)]
    if all(d == 0.0 for d in diffs):
        return 1.0
    n = len(diffs)
    observed = abs(sum(diffs) / n)
    rng = random.Random(seed)
    extreme = 0
    for _ in range(resamples):
        flipped_mean = abs(sum(d if rng.random() < 0.5 else -d for d in diffs) / n)
        if flipped_mean >= observed - 1e-12:
            extreme += 1
    return round((extreme + 1) / (resamples + 1), 6)


def holm_bonferroni(p_values: list[float], alpha: float = 0.05) -> list[dict[str, Any]]:
    """Apply step-down Holm-Bonferroni correction while preserving input order."""
    m = len(p_values)
    if m == 0:
        return []
    indexed = sorted(enumerate(p_values), key=lambda pair: pair[1])
    adjusted = [0.0] * m
    running_max = 0.0
    for rank, (orig_idx, p_val) in enumerate(indexed):
        cand = min(1.0, (m - rank) * float(p_val))
        running_max = max(running_max, cand)
        adjusted[orig_idx] = round(running_max, 6)
    return [
        {
            "unadjusted_p": round(float(p_val), 6),
            "holm_adjusted_p": adj_p,
            "significant_at_alpha": adj_p <= alpha,
        }
        for p_val, adj_p in zip(p_values, adjusted)
    ]


def evaluate_inferential_comparison(
    report: dict[str, Any],
    reference_gate_status: str | None = None,
    min_tasks: int = 25,
    resamples: int = 1000,
    seed: int = 42,
    alpha: float = 0.05,
    metrics: tuple[str, ...] = PRIMARY_WORKFLOW_METRICS,
) -> dict[str, Any]:
    """Run paired bootstrap CIs and Holm-Bonferroni only when full-study gates pass."""
    instance_count = int(report.get("instance_count", 0))
    if instance_count < min_tasks:
        return {
            "inferential_testing_enabled": False,
            "status": "blocked_below_full_study_task_count",
            "reason": f"Pilot/partial run has {instance_count} instances (< {min_tasks}); remain descriptive only.",
        }
    if reference_gate_status != "approved_for_reference_promotion":
        return {
            "inferential_testing_enabled": False,
            "status": "blocked_pending_human_reference_review",
            "reason": f"Reference review gate status is {reference_gate_status!r}; expected 'approved_for_reference_promotion'.",
        }

    by_instance: dict[str, dict[str, dict[str, Any]]] = {}
    for row in report.get("rows", []):
        by_instance.setdefault(row["instance_id"], {})[row["arm"]] = row
    paired_ids = sorted(
        inst_id
        for inst_id, arms in by_instance.items()
        if "single_agent" in arms and "multi_agent" in arms
    )
    if len(paired_ids) < min_tasks:
        return {
            "inferential_testing_enabled": False,
            "status": "blocked_incomplete_paired_instances",
            "reason": f"Only {len(paired_ids)} paired instances available (< {min_tasks}).",
        }

    metric_results: list[dict[str, Any]] = []
    raw_p_values: list[float] = []
    for metric in metrics:
        vals_a = [float(by_instance[i]["single_agent"]["metrics"][metric]) for i in paired_ids]
        vals_b = [float(by_instance[i]["multi_agent"]["metrics"][metric]) for i in paired_ids]
        ci = paired_bootstrap_ci(vals_a, vals_b, resamples=resamples, seed=seed, alpha=alpha)
        p_val = paired_sign_flip_p_value(vals_a, vals_b, seed=seed)
        raw_p_values.append(p_val)
        metric_results.append({"metric": metric, **ci})

    holm = holm_bonferroni(raw_p_values, alpha=alpha)
    comparisons = {
        res["metric"]: {**res, **adj}
        for res, adj in zip(metric_results, holm)
    }
    return {
        "inferential_testing_enabled": True,
        "status": "completed",
        "method": "paired_nonparametric_bootstrap_and_holm_bonferroni",
        "paired_instance_count": len(paired_ids),
        "resamples": resamples,
        "seed": seed,
        "alpha": alpha,
        "comparisons": comparisons,
    }
