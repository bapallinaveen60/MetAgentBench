from metagentbench.review import pending_review, promotion_status, validate_review


def test_pending_review_is_blocked():
    review = pending_review("PILOT-01", ["evidence_quality"])
    assert promotion_status(review) == "blocked_pending_human_review"


def test_approved_review_requires_all_checks_and_reviewer():
    review = {
        "status": "approved",
        "reviewer": "reviewer@example.invalid",
        "reviewed_at": "2026-12-07T00:00:00+00:00",
        "review_checks": {"evidence_quality": True},
    }
    assert validate_review(review) == []
    assert promotion_status(review) == "approved_for_reference_promotion"
