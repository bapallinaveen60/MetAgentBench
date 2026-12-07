"""Human-review gate for candidate pilot reference artifacts."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


REVIEW_STATUSES = {"pending", "approved", "rejected"}


def validate_review(review: dict[str, Any]) -> list[str]:
    """Return structural review errors without changing review state."""
    errors: list[str] = []
    if review.get("status") not in REVIEW_STATUSES:
        errors.append("status must be pending, approved, or rejected")
    checks = review.get("review_checks", {})
    if not isinstance(checks, dict) or not checks:
        errors.append("review_checks must be a non-empty mapping")
    if review.get("status") == "approved":
        if not review.get("reviewer"):
            errors.append("approved review requires reviewer")
        if not review.get("reviewed_at"):
            errors.append("approved review requires reviewed_at")
        if any(value is not True for value in checks.values()):
            errors.append("approved review requires every check to be true")
    return errors


def promotion_status(review: dict[str, Any]) -> str:
    """Return whether a candidate may be promoted to reviewed reference status."""
    errors = validate_review(review)
    if errors:
        return "blocked_invalid_review"
    if review["status"] != "approved":
        return "blocked_pending_human_review"
    return "approved_for_reference_promotion"


def pending_review(instance_id: str, checks: list[str]) -> dict[str, Any]:
    """Create an explicit pending review record."""
    return {
        "instance_id": instance_id,
        "status": "pending",
        "review_checks": {check: None for check in checks},
        "reviewer": None,
        "reviewed_at": None,
        "notes": [],
        "promotion_status": "blocked_pending_human_review",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
