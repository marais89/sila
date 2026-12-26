"""OPS-01 — a stale restore must not issue a second payment."""

from infra.recovery import exercise


def test_ops01():
    report = exercise()
    assert report["state"] == "reconciled"
    assert report["before"] == "requested"
    assert report["after"] == "paid"
    assert report["queued_before"] == 1
    assert report["queued_after"] == 0
    assert report["posted_legs"] == 3
    assert report["partner_confirmations"] == 1
    assert report["restore_ms"] >= 0
    assert report["recovery_ms"] >= report["restore_ms"]
    assert report["buyer"] == 47000
    assert report["seller"] == 250000
    assert report["carrier"] == 18000
    assert report["balanced"]
    assert report["alerts"] == ["partner_unavailable", "partner_mismatch"]
    assert report["gated"]
