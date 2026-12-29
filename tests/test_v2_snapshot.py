"""Frozen evidence and integrated offline report regression controls."""
from dataclasses import replace
from datetime import datetime, timedelta, timezone

import pytest

from marketmind.v2_demand import DailyDemand
from marketmind.v2_evidence import Evidence, EvidenceStore
from marketmind.v2_matching import ProductIdentity
from marketmind.v2_replay import ReplayPoint
from marketmind.v2_research import Observation, UnitCosts
from marketmind.v2_research_report import research_report
from marketmind.v2_scenarios import Scenario
from marketmind.v2_snapshot import EvidenceSnapshot

NOW = datetime(2026, 1, 10, tzinfo=timezone.utc)
PRODUCT = ProductIdentity("036000291452", "Fixture", "M1", "blue", 1)
KEY = PRODUCT.comparable(condition="new", destination="US", currency="USD")
OBS = Observation("fixture-other", NOW, KEY, 3000, 500, 5)
ROW = Evidence(OBS, "listing", "dataset")
CANDIDATE = Observation("fixture-candidate", NOW, KEY, 3200, 0, 3)
CASE = Scenario("base", UnitCosts(1500, 400, 50, 100, 0, 50, 1300, 30),
                260, 500, 4000, 7500)
POINT = ReplayPoint(NOW, PRODUCT, CANDIDATE, NOW, CASE, True)
DEMAND = DailyDemand(KEY, "fixture-demand", NOW.date()-timedelta(days=1), NOW, 4, True, True)


@pytest.fixture
def store(tmp_path):
    db = EvidenceStore(tmp_path / "evidence.db")
    db.import_batch([ROW])
    return db


def run(snapshot, records=(DEMAND,)):
    return research_report(
        snapshot, (POINT,), records, demand_source="fixture-demand", demand_days=1,
        minimum_usable_days=1, max_age=timedelta(days=1), minimum_contribution=300,
        minimum_margin_bps=1000, monthly_target=200000, holdout_start=NOW,
    )


def test_snapshot_is_stable_after_backfill(store):
    snapshot = EvidenceSnapshot.capture(store)
    before = run(snapshot)
    backfill = replace(ROW, listing_id="backfill", observation=replace(
        OBS, observed_at=NOW-timedelta(hours=1), item_price=100,
    ))
    store.import_batch([backfill])
    assert run(snapshot) == before
    new = EvidenceSnapshot.capture(store)
    assert new.digest != snapshot.digest
    assert run(new).rows[0].replay.review.savings != before.rows[0].replay.review.savings


def test_hash_order_independent_and_tamper_detected():
    other = replace(ROW, listing_id="other")
    a = EvidenceSnapshot((ROW, other))
    b = EvidenceSnapshot((other, ROW))
    assert a.digest == b.digest
    b.verify(a.digest)
    altered = EvidenceSnapshot((replace(ROW, dataset="different"), other))
    with pytest.raises(ValueError, match="digest mismatch"):
        altered.verify(a.digest)


def test_duplicate_snapshot_keys_rejected():
    with pytest.raises(ValueError, match="duplicate"):
        EvidenceSnapshot((ROW, ROW))


def test_snapshot_matches_store_identity_change_semantics(store):
    changed = replace(ROW, observation=replace(
        OBS, observed_at=NOW+timedelta(hours=1), identity=replace(KEY, variant="red"),
    ))
    store.import_batch([changed])
    snapshot = EvidenceSnapshot.capture(store)
    for clock in (NOW, NOW+timedelta(hours=1), NOW+timedelta(days=3)):
        options = dict(as_of=clock, max_age=timedelta(days=1))
        assert snapshot.current(KEY, **options) == store.current(KEY, **options)


def test_demand_is_descriptive_not_assumed_volume(store):
    snapshot = EvidenceSnapshot.capture(store)
    result = run(snapshot)
    row = result.rows[0]
    assert row.demand.observed_orders == 4
    assert row.replay.scenario.assumed_orders == 260
    assert row.replay.scenario.modeled_operating_result == 110540
    missing = run(snapshot, ())
    assert missing.rows[0].demand.evidence_status == "insufficient_evidence"
    assert missing.rows[0].replay.scenario == row.replay.scenario
    assert missing.demand_digest != result.demand_digest


def test_demand_hash_is_order_independent(store):
    other = replace(DEMAND, source="another-source")
    snapshot = EvidenceSnapshot.capture(store)
    assert run(snapshot, (DEMAND, other)) == run(snapshot, (other, DEMAND))


def test_future_demand_is_not_used(store):
    future = replace(DEMAND, known_at=NOW+timedelta(hours=1))
    result = run(EvidenceSnapshot.capture(store), (future,))
    assert result.rows[0].demand.missing_days == 1


def test_capture_limit_fails_instead_of_truncating(store):
    store.import_batch([replace(ROW, listing_id="other")])
    with pytest.raises(ValueError, match="snapshot row limit"):
        store.snapshot_records(limit=1)
