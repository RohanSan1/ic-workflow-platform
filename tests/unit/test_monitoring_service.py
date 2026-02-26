from __future__ import annotations

from src.services.monitoring_service import _ratio


def test_ratio_handles_zero_denominator() -> None:
    assert _ratio(10, 0) == 0.0


def test_ratio_computes_fraction() -> None:
    assert _ratio(3, 4) == 0.75
