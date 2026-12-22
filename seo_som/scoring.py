"""Turns evidence into scores. Every score runs 1 to 5, and higher is always better."""

from math import log10

from .models import Criterion, Signal


def clamp(value: float) -> float:
    return round(min(5.0, max(1.0, value)), 1)


def score_volume(monthly_searches: int) -> float:
    """1,000 searches a month scores 1; 300,000 scores 5 (log scale)."""
    return clamp(1 + 4 * log10(max(monthly_searches, 1) / 1_000) / log10(300))


def score_growth(yearly_growth: float) -> float:
    """-10% a year scores 1; +100% scores 5."""
    return clamp(1 + 4 * (yearly_growth + 0.10) / 1.10)


def score_criteria(signals: list[Signal]) -> dict[Criterion, float | None]:
    """Average each criterion's signals. No evidence means None, never a guess."""
    result: dict[Criterion, float | None] = {}
    for criterion in Criterion:
        scores = [s.score for s in signals if s.criterion == criterion]
        result[criterion] = round(sum(scores) / len(scores), 2) if scores else None
    return result


def overall(criteria: dict[Criterion, float | None]) -> tuple[float, float]:
    """Return (score, confidence). Criteria are weighted equally."""
    known = [value for value in criteria.values() if value is not None]
    if not known:
        return 0.0, 0.0
    return round(sum(known) / len(known), 2), round(len(known) / len(criteria), 2)
