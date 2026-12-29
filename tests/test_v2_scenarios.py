"""Deterministic cost, return and cash-timing negative controls."""
from dataclasses import replace

import pytest

from marketmind.v2_research import UnitCosts
from marketmind.v2_scenarios import Scenario, cash_timing, simulate, stress_test

COSTS = UnitCosts(1500, 400, 50, 100, 0, 50, 1300, 30)
BASE = Scenario("base", COSTS, 260, 500, 4000, 7500)


def test_return_reserve_rounded_and_accounted_once():
    result = simulate(BASE, delivered_revenue=3200, monthly_target=200000)
    assert result.return_reserve_per_order == 200
    assert result.per_order_contribution == 454
    assert result.modeled_operating_result == 110540
    assert result.break_even_orders == 17
    assert result.orders_for_target == 458
    assert replace(BASE, return_rate_bps=1, incremental_return_loss=1).expected_return_reserve == 1


def test_double_counting_returns_is_rejected():
    with pytest.raises(ValueError, match="second reserve"):
        replace(BASE, costs=replace(COSTS, return_reserve=1))


def test_losses_have_no_positive_order_break_even():
    case = replace(BASE, costs=replace(COSTS, shipping=1000))
    result = simulate(case, delivered_revenue=3200, monthly_target=200000)
    assert result.per_order_contribution == -146
    assert result.break_even_orders is None
    assert result.orders_for_target is None
    assert result.modeled_operating_result < 0


def test_zero_volume_does_not_erase_fixed_overhead():
    result = simulate(replace(BASE, monthly_orders=0), delivered_revenue=3200, monthly_target=0)
    assert result.modeled_operating_result == -7500


def test_stress_report_exposes_downside_even_if_upside_is_good():
    upside = replace(BASE, name="upside", monthly_orders=500)
    downside = replace(BASE, name="downside", costs=replace(COSTS, shipping=1000))
    report = stress_test((upside, BASE, downside), delivered_revenue=3200, monthly_target=200000)
    assert report.best_case_result == 219500
    assert report.worst_case_result == -45460
    assert not report.all_cases_positive
    assert not report.all_cases_meet_target


def test_zero_or_duplicate_scenarios_do_not_look_successful():
    for cases in ((), (BASE, BASE)):
        with pytest.raises(ValueError):
            stress_test(cases, delivered_revenue=3200, monthly_target=200000)


@pytest.mark.parametrize("field,value", [
    ("monthly_orders", -1), ("monthly_orders", True), ("return_rate_bps", 10001),
    ("incremental_return_loss", -1), ("fixed_overhead", 1.5),
])
def test_invalid_scenario_inputs_rejected(field, value):
    with pytest.raises(ValueError):
        replace(BASE, **{field: value})


def test_payout_delay_changes_cash_gap_not_profit():
    inputs = dict(
        daily_orders=(2, 2, 2), upfront_cost_per_order=1000,
        net_payout_per_order=1500, fixed_overhead=500,
    )
    instant = cash_timing(**inputs, payout_delay_days=0)
    delayed = cash_timing(**inputs, payout_delay_days=2)
    assert instant.minimum_starting_cash == 2500
    assert delayed.minimum_starting_cash == 6500
    assert instant.net_cash_after_final_payout == delayed.net_cash_after_final_payout == 2500
    assert delayed.modeled_operating_result == 2500


def test_loss_and_overhead_cash_reconcile_after_payouts():
    result = cash_timing(
        daily_orders=(1, 1), upfront_cost_per_order=1000, net_payout_per_order=500,
        payout_delay_days=1, fixed_overhead=100,
    )
    assert result.minimum_starting_cash == 2100
    assert result.net_cash_after_final_payout == result.modeled_operating_result == -1100


def test_no_orders_still_requires_overhead():
    result = cash_timing(
        daily_orders=(0,), upfront_cost_per_order=0, net_payout_per_order=0,
        payout_delay_days=0, fixed_overhead=100,
    )
    assert result.minimum_starting_cash == 100
    assert result.modeled_operating_result == -100


@pytest.mark.parametrize("days", [-1, 366, True])
def test_invalid_payout_delay_rejected(days):
    with pytest.raises(ValueError):
        cash_timing(
            daily_orders=(1,), upfront_cost_per_order=10, net_payout_per_order=20,
            payout_delay_days=days, fixed_overhead=0,
        )
