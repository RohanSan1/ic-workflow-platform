from __future__ import annotations

from src.api.routes.ic_decisions import compute_approval_percentage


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
