"""Evidence ingestion and deterministic as-of replay tests."""
from dataclasses import replace
from datetime import datetime, timedelta, timezone

import pytest

from marketmind.v2_evidence import Evidence, EvidenceConflict, EvidenceStore, parse_csv
from marketmind.v2_research import Comparable, Observation, UnitCosts, evaluate

NOW = datetime(2026, 1, 1, tzinfo=timezone.utc)
IDENTITY = Comparable("fixture-1", "blue", "new", "US", "USD")
OBS = Observation("fixture-source", NOW, IDENTITY, 3000, 500, 5)
RECORD = Evidence(OBS, "listing-1", "synthetic-1")
HEADER = (
    "source,listing_id,observed_at,product_id,variant,condition,destination,"
    "currency,item_price,buyer_shipping,delivery_days\n"
)
ROW = "fixture-source,listing-1,2026-01-01T00:00:00+00:00,fixture-1,blue,new,US,USD,3000,500,5\n"


@pytest.fixture
def store(tmp_path):
    return EvidenceStore(tmp_path / "research.db")


def current(store, at=NOW):
    return store.current(IDENTITY, as_of=at, max_age=timedelta(days=1))


def test_csv_round_trip_and_persistence(tmp_path):
    path = tmp_path / "research.db"
    store = EvidenceStore(path)
    result = store.import_batch(parse_csv(HEADER + ROW, dataset="synthetic-1"))
    assert result.inserted == 1
    assert current(EvidenceStore(path)) == (RECORD,)


def test_duplicate_import_is_idempotent(store):
    store.import_batch([RECORD])
    result = store.import_batch([replace(RECORD, dataset="second-import")])
    assert (result.inserted, result.duplicates, store.count()) == (0, 1, 1)
    assert current(store)[0].dataset == "synthetic-1"


def test_conflict_rolls_back_entire_batch(store):
    store.import_batch([RECORD])
    new = replace(RECORD, listing_id="listing-2")
    conflict = replace(RECORD, observation=replace(OBS, item_price=100))
    with pytest.raises(EvidenceConflict):
        store.import_batch([new, conflict])
    assert store.count() == 1
    assert current(store) == (RECORD,)


def test_latest_as_of_excludes_future_and_stale(store):
    old = replace(RECORD, observation=replace(OBS, observed_at=NOW-timedelta(days=2)))
    future = replace(RECORD, observation=replace(OBS, observed_at=NOW+timedelta(hours=1)))
    store.import_batch([old, RECORD, future])
    assert current(store) == (RECORD,)
    assert current(store, NOW+timedelta(days=3)) == ()


def test_latest_identity_change_never_revives_old_match(store):
    later = replace(
        RECORD,
        observation=replace(
            OBS, observed_at=NOW+timedelta(hours=1),
            identity=replace(IDENTITY, variant="red"),
        ),
    )
    store.import_batch([RECORD, later])
    assert current(store, NOW+timedelta(hours=1)) == ()


def test_same_listing_in_different_currencies_is_separate(store):
    other = replace(RECORD, observation=replace(
        OBS, identity=replace(IDENTITY, currency="CAD"),
    ))
    store.import_batch([RECORD, other])
    assert current(store) == (RECORD,)
    assert store.count() == 2


def test_equivalent_timezone_is_same_observation(store):
    offset = timezone(timedelta(hours=2))
    other = replace(RECORD, observation=replace(OBS, observed_at=NOW.astimezone(offset)))
    store.import_batch([RECORD])
    assert store.import_batch([other]).duplicates == 1


@pytest.mark.parametrize("row", [
    ROW.replace(",3000,", ",30.00,"),
    ROW.replace(",3000,", ",-1,"),
    ROW.replace(",3000,", ",9999999999999,"),
    ROW.replace("+00:00", ""),
    ROW.rstrip("\n") + ",extra\n",
    ROW.rsplit(",", 1)[0] + "\n",
])
def test_invalid_csv_rejected_as_whole(row):
    with pytest.raises(ValueError):
        parse_csv(HEADER + ROW + row, dataset="synthetic")


def test_bad_header_rejected():
    with pytest.raises(ValueError):
        parse_csv(HEADER.replace("listing_id", "name") + ROW, dataset="synthetic")


def test_unknown_delivery_not_zero():
    records = parse_csv(HEADER + ROW.replace(",5\n", ",\n"), dataset="synthetic")
    assert records[0].observation.delivery_days is None


def test_store_feeds_research_engine_without_external_actions(store):
    store.import_batch([RECORD])
    candidate = replace(OBS, source="fixture-candidate", item_price=3200, buyer_shipping=0)
    result = evaluate(
        candidate, tuple(r.observation for r in current(store)),
        UnitCosts(1500, 400, 50, 0, 200, 50, 1300, 30),
        now=NOW, max_age=timedelta(days=1), minimum_contribution=300,
        minimum_margin_bps=1000, supplier_reviewed=False,
    )
    assert result.savings == 300
    assert result.status == "review_required"
