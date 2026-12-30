"""Demand evidence coverage and negative controls, using synthetic aggregates."""
from dataclasses import replace
from datetime import datetime, timedelta, timezone

import pytest

from marketmind.v2_demand import DailyDemand, summarize
from marketmind.v2_research import Comparable

NOW = datetime(2026, 1, 10, 12, tzinfo=timezone.utc)
KEY = Comparable("fixture", "blue", "new", "US", "USD")
ROW = DailyDemand(KEY, "fixture-source", NOW.date()-timedelta(days=1), NOW, 4, True, True)


def report(rows, **kwargs):
    options = dict(identity=KEY, source="fixture-source", as_of=NOW, days=3,
                   minimum_usable_days=2)
    options.update(kwargs)
    return summarize(tuple(rows), **options)


def test_missing_days_do_not_become_zero_orders():
    result = report([ROW])
    assert (result.usable_days, result.missing_days, result.observed_orders) == (1, 2, 4)
    assert result.mean_orders_per_usable_day == 4
    assert result.evidence_status == "insufficient_evidence"


def test_observed_zero_is_distinct_from_missing():
    zero = replace(ROW, day=ROW.day-timedelta(days=1), orders=0)
    result = report([ROW, zero])
    assert result.coverage == pytest.approx(2 / 3)
    assert result.mean_orders_per_usable_day == 2
    assert result.evidence_status == "sufficient_descriptive_coverage"


def test_stockout_not_interpreted_as_demand():
    limited = replace(ROW, available_all_day=False)
    result = report([limited])
    assert result.availability_limited_days == 1
    assert result.mean_orders_per_usable_day is None


def test_incomplete_or_unknown_counts_excluded():
    for row in (replace(ROW, complete=False), replace(ROW, orders=None)):
        assert report([row]).incomplete_days == 1


def test_future_known_at_is_excluded():
    future = replace(ROW, known_at=NOW+timedelta(hours=1))
    assert report([future]).missing_days == 3


def test_duplicate_observations_are_not_added_twice():
    assert report([ROW, ROW]).observed_orders == 4


def test_conflict_blocks_sufficient_evidence():
    conflict = replace(ROW, orders=8)
    result = report([ROW, conflict], minimum_usable_days=1)
    assert result.conflicting_days == 1
    assert result.observed_orders == 0
    assert result.evidence_status == "insufficient_evidence"


def test_unrelated_sources_and_identities_not_pooled():
    other_source = replace(ROW, source="another")
    other_identity = replace(ROW, identity=replace(KEY, variant="red"))
    assert report([ROW, other_source, other_identity]).observed_orders == 4


def test_day_cannot_be_known_before_completion():
    with pytest.raises(ValueError):
        replace(ROW, day=NOW.date())


@pytest.mark.parametrize("orders", [-1, True, 1.5])
def test_invalid_orders_rejected(orders):
    with pytest.raises(ValueError):
        replace(ROW, orders=orders)


def test_coverage_categories_reconcile():
    second = replace(ROW, day=ROW.day-timedelta(days=1), available_all_day=False)
    result = report([ROW, second])
    assert sum((result.usable_days, result.missing_days, result.incomplete_days,
                result.availability_limited_days, result.conflicting_days)) == 3
