"""Offline matching and negative controls; labels are synthetic fixtures."""
from dataclasses import replace
from datetime import datetime, timedelta, timezone

import pytest

from marketmind.v2_evidence import Evidence, EvidenceStore
from marketmind.v2_matching import (
    LabeledPair,
    MatchStatus,
    ProductIdentity,
    compare,
    measure,
    normalize_gtin,
)
from marketmind.v2_research import Observation

PRODUCT = ProductIdentity("036000291452", "Fixture", "M1", "blue", 1)
OTHER = replace(PRODUCT, gtin="4006381333931")
NOW = datetime(2026, 1, 1, tzinfo=timezone.utc)


def test_gtin_padding_does_not_create_false_difference():
    padded = replace(PRODUCT, gtin="00036000291452")
    assert compare(PRODUCT, padded).status == MatchStatus.MATCH
    assert normalize_gtin("036000291452") == "00036000291452"


@pytest.mark.parametrize("gtin", [
    "036000291453", "00000000", "123456", "03600029145x", " 036000291452",
])
def test_invalid_barcodes_rejected(gtin):
    with pytest.raises(ValueError):
        normalize_gtin(gtin)


@pytest.mark.parametrize("attribute,value", [
    ("brand", "Different"), ("model", "M2"), ("variant", "red"), ("pack_count", 2),
])
def test_same_barcode_conflicting_attributes_require_review(attribute, value):
    conflict = replace(PRODUCT, **{attribute: value})
    assert compare(PRODUCT, conflict).status == MatchStatus.REVIEW


@pytest.mark.parametrize("attribute", ["gtin", "brand", "model", "variant", "pack_count"])
def test_missing_identity_does_not_match(attribute):
    incomplete = replace(PRODUCT, **{attribute: None})
    assert compare(PRODUCT, incomplete).status == MatchStatus.REVIEW
    with pytest.raises(ValueError):
        incomplete.comparable(condition="new", destination="US", currency="USD")


def test_different_barcode_is_not_matched():
    assert compare(PRODUCT, OTHER).status == MatchStatus.DIFFERENT


def test_pack_quantity_is_validated():
    for value in (True, 0, -1, 1.5):
        with pytest.raises(ValueError):
            replace(PRODUCT, pack_count=value)


def test_market_scope_and_variant_remain_distinct():
    def key(product, condition="new", destination="US", currency="USD"):
        return product.comparable(
            condition=condition, destination=destination, currency=currency,
        )

    assert key(PRODUCT) != key(replace(PRODUCT, pack_count=2))
    assert key(PRODUCT) != key(PRODUCT, condition="used")
    assert key(PRODUCT) != key(PRODUCT, destination="CA", currency="CAD")


def test_metrics_do_not_hide_false_matches_or_abstentions():
    incomplete = replace(PRODUCT, model=None)
    metrics = measure([
        LabeledPair(PRODUCT, PRODUCT, True),
        LabeledPair(PRODUCT, PRODUCT, False),
        LabeledPair(PRODUCT, OTHER, False),
        LabeledPair(PRODUCT, OTHER, True),
        LabeledPair(PRODUCT, incomplete, True),
        LabeledPair(PRODUCT, incomplete, False),
    ])
    assert metrics.total == 6
    assert metrics.precision == 0.5
    assert metrics.recall == pytest.approx(1 / 3)
    assert metrics.coverage == pytest.approx(2 / 3)
    assert metrics.abstained_positive == metrics.abstained_negative == 1


def test_empty_labeled_sample_has_no_performance_estimate():
    metrics = measure([])
    assert metrics.precision is None
    assert metrics.recall is None
    assert metrics.coverage is None


def test_complete_identity_integrates_with_evidence_store(tmp_path):
    store = EvidenceStore(tmp_path / "research.db")
    identity = PRODUCT.comparable(condition="new", destination="US", currency="USD")
    alternate = replace(PRODUCT, pack_count=2).comparable(
        condition="new", destination="US", currency="USD",
    )
    expected = Evidence(Observation("fixture-a", NOW, identity, 1200, 200, 3), "a", "test")
    wrong = Evidence(Observation("fixture-b", NOW, alternate, 500, 0, 2), "b", "test")
    store.import_batch([expected, wrong])
    assert store.current(identity, as_of=NOW, max_age=timedelta(days=1)) == (expected,)
