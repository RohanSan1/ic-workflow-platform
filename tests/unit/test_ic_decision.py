from __future__ import annotations

from src.api.routes.ic_decisions import compute_approval_percentage, determine_ic_decision


def test_compute_approval_percentage() -> None:
    value = compute_approval_percentage(
        {
            "a": "approve",
            "b": "approved",
            "c": "reject",
            "d": "yes",
        }
    )

    assert value == 0.75


def test_compute_approval_percentage_empty_votes() -> None:
    assert compute_approval_percentage({}) == 0.0


def test_determine_ic_decision_rejects_without_quorum() -> None:
    decision, approval, quorum_met = determine_ic_decision({"a": "approve"}, quorum_required=3, approval_threshold=0.67)
    assert decision == "deferred"
    assert approval == 1.0
    assert not quorum_met


def test_determine_ic_decision_approved_with_threshold() -> None:
    decision, approval, quorum_met = determine_ic_decision(
        {"a": "approve", "b": "approve", "c": "reject"},
        quorum_required=3,
        approval_threshold=0.66,
    )
    assert decision == "approved"
    assert round(approval, 2) == 0.67
    assert quorum_met


def test_determine_ic_decision_rejected_when_threshold_missed() -> None:
    decision, approval, quorum_met = determine_ic_decision(
        {"a": "approve", "b": "reject", "c": "reject"},
        quorum_required=3,
        approval_threshold=0.67,
    )
    assert decision == "rejected"
    assert round(approval, 2) == 0.33
    assert quorum_met
