"""Offline V2 offer research: exact comparisons and conservative economics.

All monetary inputs are integer minor units in one currency. No external calls,
credentials, orders, listing changes, or spend are supported by this module.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone


def _nonnegative_int(value: int, name: str) -> None:
    if type(value) is not int or value < 0:
        raise ValueError(f"{name} must be a nonnegative integer")


def _aware(value: datetime) -> None:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("timestamps must be timezone-aware")


@dataclass(frozen=True)
class Comparable:
    """Canonical identity; a title alone is not sufficient for a match."""

    product_id: str
    variant: str
    condition: str
    destination: str
    currency: str

    def __post_init__(self) -> None:
        for value in (self.product_id, self.variant, self.condition, self.destination):
            if not value.strip():
                raise ValueError("all comparison fields are required")
        if len(self.currency) != 3 or not self.currency.isascii() or not (
            self.currency.isalpha() and self.currency.isupper()
        ):
            raise ValueError("currency must be a three-letter uppercase code")


@dataclass(frozen=True)
class Observation:
    source: str
    observed_at: datetime
    identity: Comparable
    item_price: int
    buyer_shipping: int
    delivery_days: int | None

    def __post_init__(self) -> None:
        if not self.source.strip():
            raise ValueError("source is required")
        _aware(self.observed_at)
        _nonnegative_int(self.item_price, "item_price")
        _nonnegative_int(self.buyer_shipping, "buyer_shipping")
        if self.delivery_days is not None:
            _nonnegative_int(self.delivery_days, "delivery_days")

    @property
    def delivered_price(self) -> int:
        return self.item_price + self.buyer_shipping

    def is_current(self, now: datetime, max_age: timedelta) -> bool:
        _aware(now)
        if max_age <= timedelta(0):
            raise ValueError("max_age must be positive")
        age = now - self.observed_at
        return timedelta(0) <= age <= max_age


@dataclass(frozen=True)
class UnitCosts:
    product: int
    shipping: int
    packaging: int
    acquisition: int
    return_reserve: int
    other: int
    fee_bps: int
    fixed_fee: int

    def __post_init__(self) -> None:
        for name, value in vars(self).items():
            _nonnegative_int(value, name)
        if self.fee_bps > 10_000:
            raise ValueError("fee_bps cannot exceed 10000")

    def contribution(self, revenue: int) -> int:
        _nonnegative_int(revenue, "revenue")
        fee = (revenue * self.fee_bps + 9999) // 10000
        return revenue - (
            self.product + self.shipping + self.packaging + self.acquisition
            + self.return_reserve + self.other + fee + self.fixed_fee
        )


@dataclass(frozen=True)
class Review:
    status: str
    reasons: tuple[str, ...]
    contribution: int
    comparable_count: int
    savings: int | None
    faster_than_all_known: bool | None


def evaluate(
    candidate: Observation,
    competitors: tuple[Observation, ...],
    costs: UnitCosts,
    *,
    now: datetime,
    max_age: timedelta,
    minimum_contribution: int,
    minimum_margin_bps: int,
    supplier_reviewed: bool = False,
) -> Review:
    """Evaluate a hypothetical offer, never authorize a commercial action.

    Sources are caller-supplied observations, not independently verified facts.
    No demand prediction or sales-volume guarantee is implied.
    """
    _nonnegative_int(minimum_contribution, "minimum_contribution")
    _nonnegative_int(minimum_margin_bps, "minimum_margin_bps")
    if minimum_margin_bps > 10000:
        raise ValueError("minimum_margin_bps cannot exceed 10000")
    if type(supplier_reviewed) is not bool:
        raise ValueError("supplier_reviewed must be boolean")
    revenue = candidate.delivered_price
    profit = costs.contribution(revenue)
    matches = tuple(
        item for item in competitors
        if item.identity == candidate.identity
        and item.source != candidate.source
        and item.is_current(now, max_age)
    )
    reasons = []
    if not candidate.is_current(now, max_age):
        reasons.append("candidate_missing_current_evidence")
    if not supplier_reviewed:
        reasons.append("supplier_review_required")
    if not matches:
        reasons.append("no_current_exact_comparables")
    if revenue == 0 or profit <= 0 or profit < minimum_contribution:
        reasons.append("insufficient_contribution")
    if revenue and profit * 10000 < revenue * minimum_margin_bps:
        reasons.append("insufficient_margin")
    savings = min(item.delivered_price for item in matches) - revenue if matches else None
    faster = None
    if matches and candidate.delivery_days is not None and all(
        item.delivery_days is not None for item in matches
    ):
        faster = all(
            candidate.delivery_days < item.delivery_days
            for item in matches
            if item.delivery_days is not None
        )
    # A known strictly better comparable on one axis and no worse on the other
    # defeats the candidate on the measured dimensions. Unknown delivery abstains.
    if matches:
        if candidate.delivery_days is None or any(
            item.delivery_days is None for item in matches
        ):
            reasons.append("incomplete_delivery_evidence")
        if candidate.delivery_days is not None and any(
            item.delivery_days is not None
            and item.delivered_price <= revenue
            and item.delivery_days <= candidate.delivery_days
            and (item.delivered_price < revenue or item.delivery_days < candidate.delivery_days)
            for item in matches
        ):
            reasons.append("dominated_by_exact_comparable")
    return Review(
        "review_required" if reasons else "eligible_for_simulation",
        tuple(reasons), profit, len(matches), savings, faster,
    )


def modeled_monthly_contribution(
    contribution_per_order: int, assumed_orders: int, fixed_overhead: int,
) -> int:
    """Hypothetical operating result before income tax, not a forecast."""
    if type(contribution_per_order) is not int:
        raise ValueError("contribution_per_order must be an integer")
    _nonnegative_int(assumed_orders, "assumed_orders")
    _nonnegative_int(fixed_overhead, "fixed_overhead")
    return contribution_per_order * assumed_orders - fixed_overhead


def demo() -> Review:
    """Synthetic fixture only; no network, market data, or real transactions."""
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    identity = Comparable("fixture-1", "standard", "new", "US", "USD")
    return evaluate(
        Observation("fixture-candidate", now, identity, 3200, 0, 3),
        (Observation("fixture-competitor", now, identity, 3000, 500, 5),),
        UnitCosts(1500, 400, 50, 0, 200, 50, 1300, 30),
        now=now, max_age=timedelta(days=1), minimum_contribution=300,
        minimum_margin_bps=1000, supplier_reviewed=True,
    )


if __name__ == "__main__":
    print(demo())
