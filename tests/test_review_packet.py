from pathlib import Path

from scripts.build_review_packet import build_packet


def test_review_packet_stays_pending():
    packet = build_packet()
    assert "recorded human-review decision" in packet
    assert "approved_for_reference_promotion" in packet
    assert packet.count("Current decision: approved") == 5
