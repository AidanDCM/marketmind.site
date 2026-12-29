"""Deterministic, offline financial stress tests with explicitly assumed inputs.

Amounts are integer minor units in a single currency. No live pricing, transactions,
supplier connections, demand forecasts, or claims of real-world probabilities.
"""
from __future__ import annotations

from dataclasses import dataclass, replace

from .v2_research import UnitCosts, modeled_monthly_contribution


def _integer(value: int, name: str, maximum: int = 10**12) -> None:
    if type(value) is not int or not 0 <= value <= maximum:
        raise ValueError(f"{name} must be an integer between 0 and {maximum}")


def _ceil_fraction(numerator: int, denominator: int) -> int:
    return (numerator + denominator - 1) // denominator


@dataclass(frozen=True)
class Scenario:
    """One hypothetical month, with return loss counted only once.

    incremental_return_loss is the additional net loss per returned order relative
    to a nonreturned order, including refund, recovery, and any fee reversal.
    return_rate_bps and volume are assumptions, never estimated from this module.
    """
    name: str
    costs: UnitCosts
    monthly_orders: int
    return_rate_bps: int
    incremental_return_loss: int
    fixed_overhead: int

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("scenario name is required")
        if self.costs.return_reserve:
            raise ValueError("use incremental return loss instead of a second reserve")
        _integer(self.monthly_orders, "monthly_orders", 10**7)
        _integer(self.return_rate_bps, "return_rate_bps", 10000)
        _integer(self.incremental_return_loss, "incremental_return_loss")
        _integer(self.fixed_overhead, "fixed_overhead")
        for field, value in vars(self.costs).items():
            _integer(value, field)

    @property
    def expected_return_reserve(self) -> int:
        """Conservatively round expected incremental loss per order upward."""
        return _ceil_fraction(self.return_rate_bps * self.incremental_return_loss, 10000)


@dataclass(frozen=True)
class ScenarioResult:
    name: str
    assumed_orders: int
    per_order_contribution: int
    return_reserve_per_order: int
    modeled_operating_result: int
    break_even_orders: int | None
    orders_for_target: int | None


def simulate(
    scenario: Scenario, *, delivered_revenue: int, monthly_target: int,
) -> ScenarioResult:
    """Compare a single fixed-revenue case without changing any external offer."""
    _integer(delivered_revenue, "delivered_revenue")
    _integer(monthly_target, "monthly_target")
    reserve = scenario.expected_return_reserve
    costs = replace(scenario.costs, return_reserve=reserve)
    unit = costs.contribution(delivered_revenue)
    result = modeled_monthly_contribution(
        unit, scenario.monthly_orders, scenario.fixed_overhead,
    )
    return ScenarioResult(
        scenario.name,
        scenario.monthly_orders,
        unit,
        reserve,
        result,
        _ceil_fraction(scenario.fixed_overhead, unit) if unit > 0 else None,
        _ceil_fraction(scenario.fixed_overhead + monthly_target, unit) if unit > 0 else None,
    )


@dataclass(frozen=True)
class StressReport:
    cases: tuple[ScenarioResult, ...]
    worst_case_result: int
    best_case_result: int
    all_cases_positive: bool
    all_cases_meet_target: bool


def stress_test(
    scenarios: tuple[Scenario, ...], *, delivered_revenue: int, monthly_target: int,
) -> StressReport:
    """Report the full range, not an invented weighted success probability."""
    if not scenarios or len(scenarios) > 1000:
        raise ValueError("provide between 1 and 1000 scenarios")
    if len({case.name for case in scenarios}) != len(scenarios):
        raise ValueError("scenario names must be unique")
    cases = tuple(
        simulate(case, delivered_revenue=delivered_revenue, monthly_target=monthly_target)
        for case in scenarios
    )
    outcomes = tuple(case.modeled_operating_result for case in cases)
    return StressReport(
        cases,
        min(outcomes),
        max(outcomes),
        all(result > 0 for result in outcomes),
        all(result >= monthly_target for result in outcomes),
    )


@dataclass(frozen=True)
class CashTimingResult:
    """Simplified deterministic cash timing, separate from modeled operating profit."""
    minimum_starting_cash: int
    net_cash_after_final_payout: int
    modeled_operating_result: int


def cash_timing(
    *,
    daily_orders: tuple[int, ...],
    upfront_cost_per_order: int,
    net_payout_per_order: int,
    payout_delay_days: int,
    fixed_overhead: int,
) -> CashTimingResult:
    """Assume costs precede receipts on each day and overhead is due at day zero.

    Payouts are hypothetical, nonnegative and net of all remaining modeled variable
    costs. Refund timing, reserves, rolling holds, taxes, and credit are excluded.
    Results are scenario arithmetic, not a recommendation to spend or borrow.
    """
    if not 1 <= len(daily_orders) <= 366:
        raise ValueError("provide between 1 and 366 days")
    _integer(upfront_cost_per_order, "upfront_cost_per_order")
    _integer(net_payout_per_order, "net_payout_per_order")
    _integer(payout_delay_days, "payout_delay_days", 365)
    _integer(fixed_overhead, "fixed_overhead")
    for count in daily_orders:
        _integer(count, "daily_orders", 10**7)

    balance = -fixed_overhead
    lowest = balance
    for day in range(len(daily_orders) + payout_delay_days):
        if day < len(daily_orders):
            balance -= daily_orders[day] * upfront_cost_per_order
            lowest = min(lowest, balance)
        due_day = day - payout_delay_days
        if 0 <= due_day < len(daily_orders):
            balance += daily_orders[due_day] * net_payout_per_order
    total = sum(daily_orders) * (net_payout_per_order - upfront_cost_per_order)
    return CashTimingResult(-lowest, balance, total - fixed_overhead)
