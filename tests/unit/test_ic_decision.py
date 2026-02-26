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
    decision, approval, quorum_met, quorum_target, missing_roles = determine_ic_decision(
        {"a": "approve"},
        quorum_required=3,
        quorum_percentage=0.0,
        approval_threshold=0.67,
        required_roles=[],
    )
    assert decision == "deferred"
    assert approval == 1.0
    assert not quorum_met
    assert quorum_target == 3
    assert missing_roles == []


def test_determine_ic_decision_approved_with_threshold() -> None:
    decision, approval, quorum_met, quorum_target, missing_roles = determine_ic_decision(
        {"a": "approve", "b": "approve", "c": "reject"},
        quorum_required=3,
        quorum_percentage=0.0,
        approval_threshold=0.66,
        required_roles=[],
    )
    assert decision == "approved"
    assert round(approval, 2) == 0.67
    assert quorum_met
    assert quorum_target == 3
    assert missing_roles == []


def test_determine_ic_decision_rejected_when_threshold_missed() -> None:
    decision, approval, quorum_met, _, _ = determine_ic_decision(
        {"a": "approve", "b": "reject", "c": "reject"},
        quorum_required=3,
        quorum_percentage=0.0,
        approval_threshold=0.67,
        required_roles=[],
    )
    assert decision == "rejected"
    assert round(approval, 2) == 0.33
    assert quorum_met


def test_determine_ic_decision_defers_if_required_roles_missing() -> None:
    decision, approval, quorum_met, quorum_target, missing_roles = determine_ic_decision(
        {"alice": "approve", "bob": "approve"},
        quorum_required=1,
        quorum_percentage=0.5,
        approval_threshold=0.51,
        required_roles=["partner", "compliance"],
        voter_roles={"alice": "partner", "bob": "analyst"},
    )
    assert decision == "deferred"
    assert round(approval, 2) == 1.0
    assert not quorum_met
    assert quorum_target == 1
    assert missing_roles == ["compliance"]
