"""Combine frozen price evidence, descriptive demand, and hypothetical replay."""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone

from .v2_demand import DailyDemand, DemandSummary, summarize
from .v2_replay import ReplayEntry, ReplayPoint, replay
from .v2_snapshot import EvidenceSnapshot


@dataclass(frozen=True)
class ResearchRow:
    replay: ReplayEntry
    demand: DemandSummary


@dataclass(frozen=True)
class ResearchReport:
    evidence_digest: str
    demand_digest: str
    rows: tuple[ResearchRow, ...]


def _demand_digest(records: tuple[DailyDemand, ...]) -> str:
    rows = []
    for record in records:
        row = asdict(record)
        row["day"] = record.day.isoformat()
        row["known_at"] = record.known_at.astimezone(timezone.utc).isoformat()
        rows.append(json.dumps(row, sort_keys=True, separators=(",", ":"), ensure_ascii=True))
    payload = "marketmind-demand-v1\n" + "\n".join(sorted(rows))
    return hashlib.sha256(payload.encode("ascii")).hexdigest()


def research_report(
    snapshot: EvidenceSnapshot,
    points: tuple[ReplayPoint, ...],
    demand_records: tuple[DailyDemand, ...],
    *,
    demand_source: str,
    demand_days: int,
    minimum_usable_days: int,
    max_age: timedelta,
    minimum_contribution: int,
    minimum_margin_bps: int,
    monthly_target: int,
    holdout_start: datetime,
) -> ResearchReport:
    """Read-only report; historical demand never determines assumed sales volume.

    Digests identify inputs, not source truth. No commercial decisions or forecasts.
    """
    if type(demand_records) is not tuple or len(demand_records) > 100_000:
        raise ValueError("demand input must be a bounded frozen tuple")
    report = replay(
        snapshot, points, max_age=max_age, minimum_contribution=minimum_contribution,
        minimum_margin_bps=minimum_margin_bps, monthly_target=monthly_target,
        holdout_start=holdout_start,
    )
    rows = tuple(
        ResearchRow(
            entry,
            summarize(
                demand_records, identity=point.candidate.identity, source=demand_source,
                as_of=point.as_of, days=demand_days, minimum_usable_days=minimum_usable_days,
            ),
        )
        for entry, point in zip(report.entries, points, strict=True)
    )
    return ResearchReport(snapshot.digest, _demand_digest(demand_records), rows)
