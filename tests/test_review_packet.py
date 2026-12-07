from pathlib import Path

from scripts.build_review_packet import build_packet
from scripts.build_study_review_packet import build_study_packet


def test_review_packet_stays_pending():
    packet = build_packet()
    assert "recorded human-review decision" in packet
    assert "approved_for_reference_promotion" in packet
    assert packet.count("Current decision: approved") == 5


def test_study_review_packet_reflects_all_25_approved_candidates():
    packet = build_study_packet()
    assert "Candidate instances: 25" in packet
    assert "approved_for_reference_promotion" in packet
    assert "Option A approved" in packet
    assert packet.count("Current decision: approved") == 25
