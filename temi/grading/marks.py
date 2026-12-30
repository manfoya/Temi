"""Averages for one subject."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from enum import StrEnum

ZERO = Decimal(0)


class MissingMark(StrEnum):
    PENDING = "pending"  # left out; the average stays provisional
    ZERO = "zero"


@dataclass(frozen=True)
class MarkRules:
    scale: Decimal = Decimal(20)
    decimals: int = 2
    missing: MissingMark = MissingMark.PENDING

    def __post_init__(self) -> None:
        if self.scale <= 0:
            raise ValueError("scale must be positive")
        if self.decimals < 0:
            raise ValueError("decimals cannot be negative")

    def round(self, value: Decimal) -> Decimal:
        return value.quantize(Decimal(1).scaleb(-self.decimals), rounding=ROUND_HALF_UP)


@dataclass(frozen=True)
class Subject:
    """Marks are grouped by kind ("devoir", "examen"...). None means not entered yet."""

    code: str
    coefficient: Decimal
    weights: Mapping[str, Decimal]
    marks: Mapping[str, Sequence[Decimal | None]]

    def __post_init__(self) -> None:
        if self.coefficient <= 0:
            raise ValueError(f"{self.code}: coefficient must be positive")
        if not self.weights or any(w <= 0 for w in self.weights.values()):
            raise ValueError(f"{self.code}: every weight must be positive")
        unknown = self.marks.keys() - self.weights.keys()
        if unknown:
            raise ValueError(f"{self.code}: no weight for {', '.join(sorted(unknown))}")


@dataclass(frozen=True)
class Average:
    value: Decimal | None  # None when nothing has been marked
    complete: bool


def subject_average(subject: Subject, rules: MarkRules) -> Average:
    total = weight_used = ZERO
    complete = True
    for kind, weight in subject.weights.items():
        marks = list(subject.marks.get(kind, ())) or [None]
        for mark in marks:
            if mark is not None and not ZERO <= mark <= rules.scale:
                raise ValueError(f"{subject.code}: {mark} is outside 0-{rules.scale}")
        if rules.missing is MissingMark.ZERO:
            marks = [ZERO if m is None else m for m in marks]
        known = [m for m in marks if m is not None]
        complete = complete and len(known) == len(marks)
        if known:
            total += weight * sum(known, ZERO) / len(known)
            weight_used += weight
    if not weight_used:
        return Average(None, False)
    return Average(rules.round(total / weight_used), complete)


def weighted_average(parts: Sequence[tuple[Average, Decimal]], rules: MarkRules) -> Average:
    """Combine averages, for instance subjects by coefficient or units by credits."""
    known = [(avg.value, weight) for avg, weight in parts if avg.value is not None]
    if not known:
        return Average(None, False)
    total = sum((value * weight for value, weight in known), ZERO)
    value = rules.round(total / sum((weight for _, weight in known), ZERO))
    return Average(value, all(avg.complete for avg, _ in parts))
