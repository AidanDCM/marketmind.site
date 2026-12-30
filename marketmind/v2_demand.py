"""Descriptive demand evidence for offline research; never a sales forecast."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone

from .v2_research import Comparable


@dataclass(frozen=True)
class DailyDemand:
    """One source's aggregate observed orders, not individual customer records."""

    identity: Comparable
    source: str
    day: date
    known_at: datetime
    orders: int | None
    complete: bool
    available_all_day: bool

    def __post_init__(self) -> None:
        if not isinstance(self.source, str) or not self.source.strip():
            raise ValueError("source required")
        if type(self.day) is not date:
            raise ValueError("day must be a UTC date")
        if self.known_at.utcoffset() is None:
            raise ValueError("known_at must be timezone-aware")
        if self.known_at.astimezone(timezone.utc).date() <= self.day:
            raise ValueError("a completed daily observation cannot be known before day end")
        if self.orders is not None and (
            type(self.orders) is not int or not 0 <= self.orders <= 10**9
        ):
            raise ValueError("orders must be a bounded nonnegative integer or unknown")
        if type(self.complete) is not bool or type(self.available_all_day) is not bool:
            raise ValueError("quality flags must be boolean")


@dataclass(frozen=True)
class DemandSummary:
    days_requested: int
    usable_days: int
    missing_days: int
    incomplete_days: int
    availability_limited_days: int
    conflicting_days: int
    observed_orders: int
    mean_orders_per_usable_day: float | None
    evidence_status: str

    @property
    def coverage(self) -> float:
        return self.usable_days / self.days_requested


def summarize(
    records: tuple[DailyDemand, ...], *,
    identity: Comparable, source: str, as_of: datetime,
    days: int, minimum_usable_days: int,
) -> DemandSummary:
    """Summarize one source and product; never pool overlapping populations.

    Only complete UTC days before the clock and known by that clock are eligible.
    Availability-limited and contradictory days are excluded, not imputed as zero.
    Identical duplicate rows do not multiply counts. Missingness is reported even
    when the remaining observations meet the explicitly supplied coverage rule.
    """
    if as_of.utcoffset() is None:
        raise ValueError("as_of must be timezone-aware")
    if type(days) is not int or not 1 <= days <= 366:
        raise ValueError("days must be between 1 and 366")
    if type(minimum_usable_days) is not int or not 1 <= minimum_usable_days <= days:
        raise ValueError("minimum_usable_days must be within the window")
    if not isinstance(source, str) or not source.strip():
        raise ValueError("source required")
    if len(records) > 100_000:
        raise ValueError("research input limit exceeded")
    end = as_of.astimezone(timezone.utc).date()
    start = end - timedelta(days=days)
    by_day: dict[date, set[tuple[int | None, bool, bool]]] = {}
    for record in records:
        if (
            record.identity == identity and record.source == source
            and start <= record.day < end and record.known_at <= as_of
        ):
            by_day.setdefault(record.day, set()).add(
                (record.orders, record.complete, record.available_all_day)
            )
    missing = incomplete = limited = conflicts = usable = total = 0
    for index in range(days):
        candidates = by_day.get(start + timedelta(days=index), set())
        if not candidates:
            missing += 1
        elif len(candidates) != 1:
            conflicts += 1
        else:
            orders, complete, available = next(iter(candidates))
            if not complete or orders is None:
                incomplete += 1
            elif not available:
                limited += 1
            else:
                usable += 1
                total += orders
    status = "sufficient_descriptive_coverage" if (
        usable >= minimum_usable_days and conflicts == 0
    ) else "insufficient_evidence"
    return DemandSummary(
        days, usable, missing, incomplete, limited, conflicts, total,
        total / usable if usable else None, status,
    )
