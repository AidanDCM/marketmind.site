# V2 financial stress tests (offline)

Slice 4 extends the existing integer-minor-unit research engine with explicit
hypothetical scenario assumptions. It does not estimate market demand, authenticate
costs, change prices, or execute commerce.

Scenario accepts existing UnitCosts, assumed monthly order count, return rate in
basis points, incremental net loss per return, and monthly fixed overhead. Incremental
loss is the loss relative to a nonreturned order after refunds, recoveries and fee
reversals. Set UnitCosts.return_reserve to zero: double counting is rejected.
Reserve = ceil(return_rate_bps * incremental_loss / 10000) per order.
Contribution = delivered revenue minus all costs, including rounded fee and reserve.
Operating result = unit contribution * assumed volume minus fixed overhead.
Positive unit contribution is required for a finite break-even order calculation.
Do not include fixed overhead in the per-unit costs again.

stress_test returns every named case, min/max operating result and flags indicating
whether all cases remain positive or reach the user-supplied hypothetical target.
There are no inferred probabilities; scenario ranges are not confidence intervals.
Use one currency and consistent fee definitions per report. Taxes and customs are
not modeled separately; unknown costs must be treated as unresolved assumptions.

cash_timing is a separate simple ledger using synthetic daily counts, upfront costs,
net payouts, fixed overhead due on day zero and a fixed payout delay. Costs precede
receipts on each day, including same-day payouts. It reports the peak cash deficit
and final cumulative net cash after all modeled payouts. It does not model real
settlement schedules, taxes, reserves, rolling holds or multiple refund events.
Do not add its cash gap to operating expenses or interpret it as a funding recommendation.

No live connectors, personal financial information or purchases. No V1 migration.
Tests use synthetic cases and verify expense spikes, zero volume, negative margin,
return double-counting, rounding, delayed receipts, and reconciliation.
Focused tests: python -m pytest -q tests/test_v2_scenarios.py
Full CI required before merge. Empirical costs, independent labels and demand validation
remain outstanding.
