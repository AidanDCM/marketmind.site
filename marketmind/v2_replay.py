"""Point-in-time offline research replay, not a live trading or commerce system.

All inputs are supplied research fixtures or authorized datasets. Observation
timestamps are not proof of when evidence first became available to an operator.
No external calls, orders, forecasts or financial actions.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from itertools import pairwise
from typing import Protocol

from .v2_evidence import Evidence
from .v2_matching import ProductIdentity
from .v2_research import Comparable, Observation, Review, evaluate
from .v2_scenarios import Scenario, ScenarioResult, simulate


def _aware(value: datetime) -> None:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("replay timestamps must be timezone-aware")


@dataclass(frozen=True)
class ReplayPoint:
    """A fixed hypothetical offer and assumptions with explicit effective times."""

    as_of: datetime
    product: ProductIdentity
    candidate: Observation
    assumptions_known_at: datetime
    scenario: Scenario
    supplier_reviewed: bool = False

    def __post_init__(self) -> None:
        _aware(self.as_of)
        _aware(self.assumptions_known_at)
        if type(self.supplier_reviewed) is not bool:
            raise ValueError("supplier_reviewed must be boolean")


@dataclass(frozen=True)
class ReplayEntry:
    as_of: datetime
    partition: str
    status: str
    reasons: tuple[str, ...]
    evidence_refs: tuple[tuple[str, str, str, str], ...]
    review: Review | None
    scenario: ScenarioResult | None


@dataclass(frozen=True)
class ReplayReport:
    entries: tuple[ReplayEntry, ...]

    @property
    def evaluated(self) -> int:
        return sum(entry.review is not None for entry in self.entries)

    @property
    def blocked(self) -> int:
        return sum(entry.status != "eligible_for_simulation" for entry in self.entries)

    @property
    def holdout_count(self) -> int:
        return sum(entry.partition == "holdout" for entry in self.entries)


class EvidenceReader(Protocol):
    def current(
        self, identity: Comparable, *, as_of: datetime, max_age: timedelta,
    ) -> tuple[Evidence, ...]: ...


def replay(
    store: EvidenceReader,
    points: tuple[ReplayPoint, ...],
    *,
    max_age: timedelta,
    minimum_contribution: int,
    minimum_margin_bps: int,
    monthly_target: int,
    holdout_start: datetime,
) -> ReplayReport:
    """Replay strictly increasing clocks with a chronological holdout boundary.

    No model is trained or tuned. The split labels research and holdout periods
    for reporting only. Each scenario is an independent hypothetical month,
    so the monthly results must never be summed across replay timestamps.
    The store is expected to be frozen by the caller for reproducibility.
    """
    _aware(holdout_start)
    if not 1 <= len(points) <= 1000:
        raise ValueError("provide between 1 and 1000 replay points")
    if max_age <= timedelta(0):
        raise ValueError("max_age must be positive")
    for name, value in (
        ("minimum_contribution", minimum_contribution),
        ("minimum_margin_bps", minimum_margin_bps),
        ("monthly_target", monthly_target),
    ):
        if type(value) is not int or value < 0:
            raise ValueError(f"{name} must be a nonnegative integer")
    if minimum_margin_bps > 10000 or monthly_target > 10**12:
        raise ValueError("replay policy exceeds research bounds")
    if any(left.as_of >= right.as_of for left, right in pairwise(points)):
        raise ValueError("replay clocks must be strictly increasing")

    entries = []
    for point in points:
        partition = "holdout" if point.as_of >= holdout_start else "research"
        blockers = []
        if point.assumptions_known_at > point.as_of:
            blockers.append("future_assumptions")
        if point.candidate.observed_at > point.as_of:
            blockers.append("future_candidate")
        identity = point.candidate.identity
        if not point.product.complete:
            blockers.append("incomplete_identity")
        elif point.product.comparable(
            condition=identity.condition,
            destination=identity.destination,
            currency=identity.currency,
        ) != identity:
            blockers.append("candidate_identity_mismatch")
        if blockers:
            entries.append(ReplayEntry(
                point.as_of, partition, "review_required", tuple(blockers), (), None, None,
            ))
            continue

        observations = tuple(
            record for record in store.current(
                identity, as_of=point.as_of, max_age=max_age,
            )
            if record.observation.source != point.candidate.source
        )
        costs = replace(
            point.scenario.costs, return_reserve=point.scenario.expected_return_reserve,
        )
        review = evaluate(
            point.candidate, tuple(record.observation for record in observations), costs,
            now=point.as_of, max_age=max_age, minimum_contribution=minimum_contribution,
            minimum_margin_bps=minimum_margin_bps, supplier_reviewed=point.supplier_reviewed,
        )
        refs = tuple(
            (record.observation.source, record.listing_id,
             record.observation.observed_at.isoformat(), record.dataset)
            for record in observations
        )
        scenario = None
        if review.status == "eligible_for_simulation":
            scenario = simulate(
                point.scenario, delivered_revenue=point.candidate.delivered_price,
                monthly_target=monthly_target,
            )
        entries.append(ReplayEntry(
            point.as_of, partition, review.status, review.reasons, refs, review, scenario,
        ))
    return ReplayReport(tuple(entries))
