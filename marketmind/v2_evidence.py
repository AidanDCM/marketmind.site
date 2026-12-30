"""Local, append-only evidence storage for authorized offline research datasets.

No network, credentials, real orders, or marketplace execution. The caller is
responsible for the authenticity and lawful use of supplied evidence.
"""
from __future__ import annotations

import csv
import io
import re
import sqlite3
from collections.abc import Iterable
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .v2_research import Comparable, Observation

FIELDS = (
    "source", "listing_id", "observed_at", "product_id", "variant", "condition",
    "destination", "currency", "item_price", "buyer_shipping", "delivery_days",
)
MAX_ROWS = 10_000
MAX_MINOR_UNITS = 10**12


def _timestamp(value: datetime) -> str:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("timestamp must be timezone-aware")
    return value.astimezone(timezone.utc).isoformat(timespec="microseconds")


def _text(value: str, name: str) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > 512:
        raise ValueError(f"invalid {name}")
    if value != value.strip():
        raise ValueError(f"{name} must not have surrounding whitespace")
    return value


def _number(value: str, name: str) -> int:
    if not re.fullmatch(r"[0-9]{1,13}", value):
        raise ValueError(f"invalid integer {name}")
    result = int(value)
    if result > MAX_MINOR_UNITS:
        raise ValueError(f"{name} exceeds research bounds")
    return result


@dataclass(frozen=True)
class Evidence:
    observation: Observation
    listing_id: str
    dataset: str

    def __post_init__(self) -> None:
        obs = self.observation
        for field, value in (
            ("source", obs.source), ("listing_id", self.listing_id),
            ("dataset", self.dataset), *vars(obs.identity).items(),
        ):
            _text(value, field)
        for value in (obs.item_price, obs.buyer_shipping, obs.delivery_days):
            if value is not None and value > MAX_MINOR_UNITS:
                raise ValueError("numeric evidence exceeds research bounds")

    def values(self) -> tuple:
        obs = self.observation
        i = obs.identity
        return (
            obs.source, self.listing_id, _timestamp(obs.observed_at),
            i.destination, i.currency, i.product_id, i.variant, i.condition,
            obs.item_price, obs.buyer_shipping, obs.delivery_days, self.dataset,
        )


@dataclass(frozen=True)
class ImportResult:
    inserted: int
    duplicates: int


class EvidenceConflict(ValueError):
    """A previously recorded observation has a different payload."""


def parse_csv(text: str, *, dataset: str) -> tuple[Evidence, ...]:
    """Strict canonical CSV format; reject the entire batch on invalid rows."""
    _text(dataset, "dataset")
    if len(text) > 10_000_000:
        raise ValueError("CSV exceeds research size limit")
    reader = csv.DictReader(io.StringIO(text, newline=""), strict=True)
    if tuple(reader.fieldnames or ()) != FIELDS:
        raise ValueError("CSV headers must exactly match the canonical format")
    records = []
    try:
        for row in reader:
            if len(records) >= MAX_ROWS:
                raise ValueError("too many CSV rows")
            if None in row or any(value is None for value in row.values()):
                raise ValueError("incorrect number of columns")
            identity = Comparable(
                row["product_id"], row["variant"], row["condition"],
                row["destination"], row["currency"],
            )
            obs = Observation(
                row["source"], datetime.fromisoformat(row["observed_at"]), identity,
                _number(row["item_price"], "item_price"),
                _number(row["buyer_shipping"], "buyer_shipping"),
                None if row["delivery_days"] == "" else _number(
                    row["delivery_days"], "delivery_days"
                ),
            )
            records.append(Evidence(obs, row["listing_id"], dataset))
    except (ValueError, csv.Error) as exc:
        raise ValueError(f"CSV row {reader.line_num}: {exc}") from exc
    return tuple(records)


_SCHEMA = """
CREATE TABLE IF NOT EXISTS evidence (
    source TEXT NOT NULL,
    listing_id TEXT NOT NULL,
    observed_at TEXT NOT NULL,
    destination TEXT NOT NULL,
    currency TEXT NOT NULL,
    product_id TEXT NOT NULL,
    variant TEXT NOT NULL,
    condition TEXT NOT NULL,
    item_price INTEGER NOT NULL CHECK(item_price >= 0),
    buyer_shipping INTEGER NOT NULL CHECK(buyer_shipping >= 0),
    delivery_days INTEGER CHECK(delivery_days >= 0),
    dataset TEXT NOT NULL,
    PRIMARY KEY(source, listing_id, observed_at, destination, currency)
);
CREATE INDEX IF NOT EXISTS evidence_scope_time
    ON evidence(destination, currency, observed_at);
"""


class EvidenceStore:
    """Isolated SQLite research database; first provenance survives duplicate imports."""

    def __init__(self, path: str | Path):
        self.path = str(path)
        if self.path == ":memory:" or not self.path:
            raise ValueError("use a dedicated persistent research database path")
        with closing(sqlite3.connect(self.path)) as db, db:
            db.executescript(_SCHEMA)

    def import_batch(self, records: Iterable[Evidence]) -> ImportResult:
        inserted = duplicates = 0
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            for n, record in enumerate(records, 1):
                if n > MAX_ROWS:
                    raise ValueError("too many evidence records")
                values = record.values()
                existing = db.execute(
                    """SELECT product_id, variant, condition, item_price,
                              buyer_shipping, delivery_days
                       FROM evidence WHERE source=? AND listing_id=?
                         AND observed_at=? AND destination=? AND currency=?""",
                    values[:5],
                ).fetchone()
                if existing is not None:
                    if existing != values[5:11]:
                        raise EvidenceConflict(f"conflicting observation at batch row {n}")
                    duplicates += 1
                    continue
                db.execute("INSERT INTO evidence VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", values)
                inserted += 1
        return ImportResult(inserted, duplicates)

    def current(
        self, identity: Comparable, *, as_of: datetime, max_age: timedelta,
    ) -> tuple[Evidence, ...]:
        """Latest observation per listing as of the research clock, exact identity only.

        Rank before filtering identity so a listing whose identity has changed does
        not revive an obsolete match. No future observations are visible to replay.
        """
        if max_age <= timedelta(0):
            raise ValueError("max_age must be positive")
        upper = _timestamp(as_of)
        lower = _timestamp(as_of - max_age)
        with closing(sqlite3.connect(self.path)) as db:
            rows = db.execute(
                """WITH ranked AS (
                    SELECT *, ROW_NUMBER() OVER (
                        PARTITION BY source, listing_id, destination, currency
                        ORDER BY observed_at DESC
                    ) AS rank
                    FROM evidence WHERE destination=? AND currency=?
                      AND observed_at BETWEEN ? AND ?
                )
                SELECT source, listing_id, observed_at, item_price, buyer_shipping,
                       delivery_days, dataset
                FROM ranked WHERE rank=1 AND product_id=? AND variant=? AND condition=?
                ORDER BY source, listing_id""",
                (identity.destination, identity.currency, lower, upper,
                 identity.product_id, identity.variant, identity.condition),
            ).fetchall()
        return tuple(
            Evidence(
                Observation(source, datetime.fromisoformat(ts), identity, price, ship, days),
                listing, dataset,
            )
            for source, listing, ts, price, ship, days, dataset in rows
        )

    def snapshot_records(self, *, limit: int = 100_000) -> tuple[Evidence, ...]:
        """Capture one consistent ordered read, rejecting oversize input."""
        if type(limit) is not int or not 1 <= limit <= 100_000:
            raise ValueError("invalid snapshot row limit")
        with closing(sqlite3.connect(self.path)) as db:
            rows = db.execute(
                """SELECT source, listing_id, observed_at, destination, currency,
                          product_id, variant, condition, item_price, buyer_shipping,
                          delivery_days, dataset
                   FROM evidence ORDER BY source, listing_id, observed_at,
                          destination, currency LIMIT ?""",
                (limit + 1,),
            ).fetchall()
        if len(rows) > limit:
            raise ValueError("snapshot row limit exceeded")
        return tuple(
            Evidence(
                Observation(
                    source, datetime.fromisoformat(ts),
                    Comparable(product, variant, condition, destination, currency),
                    price, shipping, days,
                ),
                listing, dataset,
            )
            for (source, listing, ts, destination, currency, product, variant,
                 condition, price, shipping, days, dataset) in rows
        )

    def count(self) -> int:
        with closing(sqlite3.connect(self.path)) as db:
            return int(db.execute("SELECT COUNT(*) FROM evidence").fetchone()[0])
