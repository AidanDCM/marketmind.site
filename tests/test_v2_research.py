"""V2 offline research invariants; no live services."""

from dataclasses import replace
from datetime import datetime, timedelta, timezone

import pytest

from marketmind.v2_research import (
    Comparable,
    Observation,
    UnitCosts,
    demo,
    evaluate,
    modeled_monthly_contribution,
)

NOW = datetime(2026, 1, 1, tzinfo=timezone.utc)
IDENTITY = Comparable("fixture", "blue", "new", "US", "USD")
CANDIDATE = Observation("candidate", NOW, IDENTITY, 3200, 0, 3)
COMPETITOR = Observation("competitor", NOW, IDENTITY, 3000, 500, 5)
COSTS = UnitCosts(1500, 400, 50, 0, 200, 50, 1300, 30)


def review(candidate=CANDIDATE, competitors=(COMPETITOR,), **kwargs):
    params = dict(
        now=NOW, max_age=timedelta(days=1), minimum_contribution=300,
        minimum_margin_bps=1000, supplier_reviewed=True,
    )
    params.update(kwargs)
    return evaluate(candidate, competitors, COSTS, **params)


def test_demo_is_simulation_only():
    result = demo()
    assert result.status == "eligible_for_simulation"
    assert result.contribution == 554
    assert result.savings == 300
    assert result.faster_than_all_known is True


@pytest.mark.parametrize("field,value", [
    ("product_id", "other"), ("variant", "red"), ("condition", "used"),
    ("destination", "CA"), ("currency", "CAD"),
])
def test_different_offer_is_not_a_comparable(field, value):
    other = replace(COMPETITOR, identity=replace(IDENTITY, **{field: value}))
    result = review(competitors=(other,))
    assert result.comparable_count == 0
    assert result.savings is None
    assert result.status == "review_required"


@pytest.mark.parametrize("delta", [timedelta(days=-2), timedelta(seconds=1)])
def test_stale_or_future_observation_cannot_qualify(delta):
    result = review(competitors=(replace(COMPETITOR, observed_at=NOW + delta),))
    assert result.status == "review_required"
    assert result.comparable_count == 0


def test_stale_candidate_blocks_research_qualification():
    result = review(candidate=replace(CANDIDATE, observed_at=NOW-timedelta(days=2)))
    assert "candidate_missing_current_evidence" in result.reasons


def test_supplier_review_is_not_assumed():
    assert "supplier_review_required" in review(supplier_reviewed=False).reasons


def test_own_source_does_not_count_as_competitor():
    assert review(competitors=(CANDIDATE,)).comparable_count == 0


def test_missing_delivery_estimate_is_unknown():
    result = review(competitors=(replace(COMPETITOR, delivery_days=None),))
    assert result.faster_than_all_known is None
    assert result.status == "review_required"
    assert "incomplete_delivery_evidence" in result.reasons


def test_low_price_does_not_override_profit_floor():
    result = review(candidate=replace(CANDIDATE, item_price=2000))
    assert result.status == "review_required"
    assert "insufficient_contribution" in result.reasons


def test_free_shipping_still_has_supplier_shipping_cost():
    assert COSTS.contribution(3200) == 554
    assert replace(COSTS, shipping=0).contribution(3200) == 954


def test_percentage_fee_rounds_up_conservatively():
    costs = UnitCosts(0, 0, 0, 0, 0, 0, 1300, 0)
    assert costs.contribution(101) == 87


def test_fixed_overhead_and_losses_are_counted():
    assert modeled_monthly_contribution(800, 260, 7500) == 200500
    assert modeled_monthly_contribution(-100, 5, 50) == -550


@pytest.mark.parametrize("bad", [-1, 1.5, True])
def test_invalid_money_rejected(bad):
    with pytest.raises(ValueError):
        replace(COSTS, product=bad)


def test_naive_timestamps_are_rejected():
    with pytest.raises(ValueError):
        replace(CANDIDATE, observed_at=NOW.replace(tzinfo=None))


def test_profitable_but_ten_times_costlier_and_slower_offer_is_blocked():
    candidate = replace(CANDIDATE, item_price=30000, delivery_days=20)
    rival = replace(COMPETITOR, item_price=3000, buyer_shipping=0, delivery_days=2)
    result = review(candidate, (rival,))
    assert result.contribution > 0
    assert result.status == "review_required"
    assert "dominated_by_exact_comparable" in result.reasons


@pytest.mark.parametrize("price,days", [(3200, 2), (3100, 3)])
def test_equal_on_one_dimension_and_worse_on_other_blocks(price, days):
    rival = replace(COMPETITOR, item_price=price, buyer_shipping=0, delivery_days=days)
    assert "dominated_by_exact_comparable" in review(competitors=(rival,)).reasons


@pytest.mark.parametrize("price,days", [(3000, 5), (3500, 2), (3200, 3)])
def test_tradeoffs_and_exact_ties_are_not_dominated(price, days):
    rival = replace(COMPETITOR, item_price=price, buyer_shipping=0, delivery_days=days)
    assert review(competitors=(rival,)).status == "eligible_for_simulation"


def test_missing_candidate_delivery_blocks():
    result = review(candidate=replace(CANDIDATE, delivery_days=None))
    assert "incomplete_delivery_evidence" in result.reasons
    assert result.status == "review_required"


def test_known_dominance_still_blocks_with_unknown_rival():
    rival = replace(COMPETITOR, item_price=1000, buyer_shipping=0, delivery_days=1)
    unknown = replace(COMPETITOR, source="unknown", delivery_days=None)
    result = review(competitors=(rival, unknown))
    assert "dominated_by_exact_comparable" in result.reasons
    assert "incomplete_delivery_evidence" in result.reasons
