"""Conservative offline product identity resolution and labeled quality metrics.

A valid barcode checksum is not proof of authenticity or actual product identity.
No title similarity alone, network access, or marketplace execution is supported.
"""
from __future__ import annotations

import json
import re
from collections.abc import Iterable
from dataclasses import dataclass
from enum import Enum

from .v2_research import Comparable


def normalize_gtin(value: str) -> str:
    """Validate an explicitly supplied GTIN-8/12/13/14 and pad to GTIN-14."""
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]+", value):
        raise ValueError("GTIN must contain ASCII digits only")
    if len(value) not in (8, 12, 13, 14) or not value.strip("0"):
        raise ValueError("invalid GTIN length or all-zero identifier")
    checksum = sum(
        int(digit) * (3 if index % 2 == 0 else 1)
        for index, digit in enumerate(reversed(value[:-1]))
    )
    if (checksum + int(value[-1])) % 10:
        raise ValueError("invalid GTIN check digit")
    return value.zfill(14)


@dataclass(frozen=True)
class ProductIdentity:
    """Caller-provided attributes; unknown fields remain unknown, not wildcards."""

    gtin: str | None = None
    brand: str | None = None
    model: str | None = None
    variant: str | None = None
    pack_count: int | None = None

    def __post_init__(self) -> None:
        if self.gtin is not None:
            object.__setattr__(self, "gtin", normalize_gtin(self.gtin))
        for value in (self.brand, self.model, self.variant):
            if value is not None and (
                not isinstance(value, str) or not value.strip()
                or value != value.strip() or len(value) > 120
            ):
                raise ValueError("identity attributes must be nonempty bounded strings")
        if self.pack_count is not None and (
            type(self.pack_count) is not int or not 1 <= self.pack_count <= 10000
        ):
            raise ValueError("pack_count must be a positive bounded integer")

    @property
    def complete(self) -> bool:
        return all(
            value is not None for value in (
                self.gtin, self.brand, self.model, self.variant, self.pack_count,
            )
        )

    def comparable(self, *, condition: str, destination: str, currency: str) -> Comparable:
        """Produce a canonical research key only from complete identity fields."""
        if not self.complete:
            raise ValueError("incomplete identity cannot form an exact comparable")
        attributes = json.dumps(
            [self.brand, self.model, self.variant, self.pack_count],
            ensure_ascii=False, separators=(",", ":"),
        )
        return Comparable(
            f"gtin:{self.gtin}", attributes, condition, destination, currency,
        )


class MatchStatus(str, Enum):
    MATCH = "match"
    DIFFERENT = "different"
    REVIEW = "review"


@dataclass(frozen=True)
class MatchResult:
    status: MatchStatus
    reasons: tuple[str, ...]


def compare(left: ProductIdentity, right: ProductIdentity) -> MatchResult:
    """Require matching GTIN and complete exact attributes; abstain on conflicts."""
    if left.gtin and right.gtin and left.gtin != right.gtin:
        return MatchResult(MatchStatus.DIFFERENT, ("different_gtin",))
    conflicts = tuple(
        name for name in ("brand", "model", "variant", "pack_count")
        if getattr(left, name) is not None and getattr(right, name) is not None
        and getattr(left, name) != getattr(right, name)
    )
    if conflicts:
        return MatchResult(MatchStatus.REVIEW, conflicts)
    if not left.complete or not right.complete:
        return MatchResult(MatchStatus.REVIEW, ("missing_identity_evidence",))
    return MatchResult(MatchStatus.MATCH, ("exact_gtin_and_attributes",))


@dataclass(frozen=True)
class LabeledPair:
    left: ProductIdentity
    right: ProductIdentity
    same_product: bool

    def __post_init__(self) -> None:
        if type(self.same_product) is not bool:
            raise ValueError("ground-truth label must be boolean")


@dataclass(frozen=True)
class MatchMetrics:
    true_positive: int
    false_positive: int
    true_negative: int
    false_negative: int
    abstained_positive: int
    abstained_negative: int

    @property
    def total(self) -> int:
        return sum(vars(self).values())

    @property
    def precision(self) -> float | None:
        denominator = self.true_positive + self.false_positive
        return self.true_positive / denominator if denominator else None

    @property
    def recall(self) -> float | None:
        denominator = self.true_positive + self.false_negative + self.abstained_positive
        return self.true_positive / denominator if denominator else None

    @property
    def coverage(self) -> float | None:
        if not self.total:
            return None
        return 1 - (self.abstained_positive + self.abstained_negative) / self.total


def measure(pairs: Iterable[LabeledPair]) -> MatchMetrics:
    """Evaluate against independently supplied labels, including abstentions."""
    counts = [0] * 6
    for pair in pairs:
        status = compare(pair.left, pair.right).status
        if status == MatchStatus.MATCH:
            index = 0 if pair.same_product else 1
        elif status == MatchStatus.DIFFERENT:
            index = 3 if pair.same_product else 2
        else:
            index = 4 if pair.same_product else 5
        counts[index] += 1
    return MatchMetrics(*counts)
