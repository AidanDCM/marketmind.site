"""Offline chronological replay integration and anti-lookahead negative controls."""
from dataclasses import replace
from datetime import datetime, timedelta, timezone

import pytest

from marketmind.v2_evidence import Evidence, EvidenceStore
from marketmind.v2_matching import ProductIdentity
from marketmind.v2_replay import ReplayPoint, replay
from marketmind.v2_research import Observation, UnitCosts
from marketmind.v2_scenarios import Scenario

NOW = datetime(2026, 1, 1, tzinfo=timezone.utc)
PRODUCT = ProductIdentity("036000291452", "Fixture", "M1", "blue", 1)
KEY = PRODUCT.comparable(condition="new", destination="US", currency="USD")
CANDIDATE = Observation("fixture-candidate", NOW, KEY, 3200, 0, 3)
COMPETITOR = Observation("fixture-other", NOW, KEY, 3000, 500, 5)
SCENARIO = Scenario("base", UnitCosts(1500, 400, 50, 100, 0, 50, 1300, 30),
                    260, 500, 4000, 7500)
POINT = ReplayPoint(NOW, PRODUCT, CANDIDATE, NOW, SCENARIO, True)


@pytest.fixture
def store(tmp_path):
    db = EvidenceStore(tmp_path / "replay.db")
    db.import_batch([Evidence(COMPETITOR, "fixture-listing", "fixture-dataset")])
    return db


def run(store, points=(POINT,), **kwargs):
    policy = dict(max_age=timedelta(days=1), minimum_contribution=300,
                  minimum_margin_bps=1000, monthly_target=200000,
                  holdout_start=NOW+timedelta(hours=1))
    policy.update(kwargs)
    return replay(store, points, **policy)


def test_replay_reconciles_comparison_and_scenario(store):
    report = run(store)
    entry = report.entries[0]
    assert report.evaluated == 1 and report.blocked == 0
    assert entry.review.savings == 300
    assert entry.review.contribution == entry.scenario.per_order_contribution == 454
    assert entry.scenario.modeled_operating_result == 110540
    assert entry.evidence_refs == (
        ("fixture-other", "fixture-listing", NOW.isoformat(), "fixture-dataset"),
    )
    assert run(store) == report


def test_future_prices_do_not_change_earlier_replay(store):
    before = run(store)
    future = replace(COMPETITOR, observed_at=NOW+timedelta(hours=1), item_price=100)
    store.import_batch([Evidence(future, "fixture-listing", "future-fixture")])
    assert run(store) == before
    later = replace(POINT, as_of=NOW+timedelta(hours=1))
    report = run(store, (POINT, later))
    assert report.holdout_count == 1
    assert report.entries[1].partition == "holdout"
    assert report.entries[1].review.savings == -2600


@pytest.mark.parametrize("field", ["candidate", "assumptions"])
def test_future_inputs_are_blocked_without_calculation(store, field):
    future = NOW+timedelta(seconds=1)
    point = replace(POINT, candidate=replace(CANDIDATE, observed_at=future))
    if field == "assumptions":
        point = replace(POINT, assumptions_known_at=future)
    entry = run(store, (point,)).entries[0]
    assert entry.status == "review_required"
    assert entry.review is entry.scenario is None


def test_unknown_identity_abstains(store):
    point = replace(POINT, product=replace(PRODUCT, gtin=None))
    entry = run(store, (point,)).entries[0]
    assert entry.reasons == ("incomplete_identity",)
    assert entry.review is None


def test_wrong_variant_is_blocked(store):
    point = replace(POINT, product=replace(PRODUCT, variant="red"))
    assert run(store, (point,)).entries[0].reasons == ("candidate_identity_mismatch",)


def test_missing_supplier_review_never_simulates_qualified_case(store):
    point = replace(POINT, supplier_reviewed=False)
    entry = run(store, (point,)).entries[0]
    assert "supplier_review_required" in entry.reasons
    assert entry.scenario is None


def test_expired_data_blocks_case(store):
    point = replace(POINT, as_of=NOW+timedelta(days=2))
    entry = run(store, (point,)).entries[0]
    assert "no_current_exact_comparables" in entry.reasons
    assert entry.scenario is None


def test_duplicate_or_reversed_clocks_rejected(store):
    later = replace(POINT, as_of=NOW+timedelta(hours=1))
    for points in ((POINT, POINT), (later, POINT), ()):
        with pytest.raises(ValueError):
            run(store, points)


def test_naive_or_invalid_policy_rejected(store):
    with pytest.raises(ValueError):
        run(store, holdout_start=NOW.replace(tzinfo=None))
    with pytest.raises(ValueError):
        run(store, minimum_margin_bps=10001)


def test_replay_does_not_modify_evidence(store):
    count = store.count()
    run(store)
    assert store.count() == count


def test_replay_does_not_simulate_dominated_profitable_offer(store):
    candidate = replace(CANDIDATE, item_price=30000, delivery_days=20)
    entry = run(store, (replace(POINT, candidate=candidate),)).entries[0]
    assert entry.review.contribution > 0
    assert "dominated_by_exact_comparable" in entry.reasons
    assert entry.status == "review_required"
    assert entry.scenario is None
