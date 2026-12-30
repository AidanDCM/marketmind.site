"""Frozen, content-addressed offline research evidence.

Hashes detect changes to supplied content, not authenticity or first availability.
No network access, credentials, customer records, or commercial actions.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timedelta

from .v2_evidence import Evidence, EvidenceStore
from .v2_research import Comparable

MAX_SNAPSHOT_ROWS = 100_000


@dataclass(frozen=True)
class EvidenceSnapshot:
    records: tuple[Evidence, ...]

    def __post_init__(self) -> None:
        if type(self.records) is not tuple or len(self.records) > MAX_SNAPSHOT_ROWS:
            raise ValueError("snapshot requires a bounded tuple of evidence")
        keys = [record.values()[:5] for record in self.records]
        if len(set(keys)) != len(keys):
            raise ValueError("duplicate observation keys in snapshot")
        object.__setattr__(
            self, "records", tuple(sorted(self.records, key=lambda row: row.values()[:5])),
        )

    @classmethod
    def capture(cls, store: EvidenceStore) -> EvidenceSnapshot:
        return cls(store.snapshot_records(limit=MAX_SNAPSHOT_ROWS))

    @property
    def digest(self) -> str:
        hasher = hashlib.sha256(b"marketmind-evidence-v1\n")
        for record in self.records:
            line = json.dumps(
                record.values(), ensure_ascii=True, separators=(",", ":"), allow_nan=False,
            )
            hasher.update(line.encode("ascii") + b"\n")
        return hasher.hexdigest()

    def verify(self, expected_digest: str) -> None:
        if self.digest != expected_digest:
            raise ValueError("evidence snapshot digest mismatch")

    def current(
        self, identity: Comparable, *, as_of: datetime, max_age: timedelta,
    ) -> tuple[Evidence, ...]:
        """Mirror store semantics on a frozen input; rank before identity filtering."""
        if as_of.utcoffset() is None or max_age <= timedelta(0):
            raise ValueError("invalid research clock or freshness window")
        latest: dict[tuple[str, str], Evidence] = {}
        for record in self.records:
            obs = record.observation
            if (
                obs.identity.destination != identity.destination
                or obs.identity.currency != identity.currency
                or not obs.is_current(as_of, max_age)
            ):
                continue
            key = (obs.source, record.listing_id)
            previous = latest.get(key)
            if previous is None or obs.observed_at > previous.observation.observed_at:
                latest[key] = record
        return tuple(
            latest[key] for key in sorted(latest)
            if latest[key].observation.identity == identity
        )
