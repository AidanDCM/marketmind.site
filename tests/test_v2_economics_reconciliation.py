"""Reconcile V1 and V2 contribution under identical cent-exact inputs."""

from decimal import Decimal

import pytest

from marketmind.math_engine import calculate_unit_economics
from marketmind.schemas import ProductCostInput
from marketmind.v2_research import UnitCosts


def dollars(cents: int) -> float:
    return cents / 100


@pytest.mark.parametrize(
    "revenue,costs",
    [
        (3200, UnitCosts(1500, 400, 50, 0, 200, 50, 1300, 30)),
        (5900, UnitCosts(1800, 800, 150, 1400, 200, 50, 0, 350)),
        (3900, UnitCosts(1600, 900, 150, 1800, 200, 50, 0, 250)),
        (4900, UnitCosts(1200, 2200, 200, 1000, 300, 50, 0, 300)),
        (101, UnitCosts(0, 0, 0, 0, 0, 0, 1300, 0)),
        (1000, UnitCosts(1000, 0, 0, 0, 0, 0, 0, 0)),
    ],
)
def test_v1_v2_contribution_matches_when_fees_and_costs_are_identical(revenue, costs):
    fee = (revenue * costs.fee_bps + 9999) // 10000
    legacy = calculate_unit_economics(
        ProductCostInput(
            product_name="reconciliation fixture",
            sale_price=dollars(revenue),
            product_cost=dollars(costs.product),
            packaging_cost=dollars(costs.packaging),
            shipping_cost=dollars(costs.shipping),
            platform_fee=dollars(fee),
            payment_fee=dollars(costs.fixed_fee),
            refund_allowance=dollars(costs.return_reserve),
            software_allocation=dollars(costs.other),
            estimated_cac=dollars(costs.acquisition),
        )
    )
    legacy_cents = int(Decimal(str(legacy.estimated_contribution_profit)) * 100)
    assert legacy_cents == costs.contribution(revenue)


def test_pnl_documented_fixture_includes_software_allocation():
    costs = UnitCosts(1800, 800, 150, 1400, 200, 50, 0, 350)
    assert costs.contribution(5900) == 1150
