from pathlib import Path

from scripts.build_review_packet import build_packet


def test_review_packet_stays_pending():
    packet = build_packet()
    assert "not an approval" in packet
    assert "blocked_pending_human_review" in packet
    assert packet.count("Current decision: pending") == 5
