"""Semester decisions for universities (LMD system)."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from decimal import Decimal
from enum import StrEnum

from temi.grading.marks import Average, MarkRules, Subject, subject_average, weighted_average
from temi.grading.resits import ResitRule, apply_resit


class UnitStatus(StrEnum):
    VALIDATED = "validated"
    COMPENSATED = "compensated"
    FAILED = "failed"
    PENDING = "pending"


@dataclass(frozen=True)
class LmdPolicy:
    marks: MarkRules = field(default_factory=MarkRules)
    pass_mark: Decimal = Decimal(10)
    compensation: bool = True
    compensation_mark: Decimal = Decimal(10)  # semester average that opens compensation
    eliminatory_mark: Decimal | None = None  # a unit below it blocks compensation
    resit: ResitRule = ResitRule.BEST

    def __post_init__(self) -> None:
        limits = (self.pass_mark, self.compensation_mark, self.eliminatory_mark)
        if any(m is not None and not 0 <= m <= self.marks.scale for m in limits):
            raise ValueError("every limit must be within the scale")


@dataclass(frozen=True)
class Unit:
    code: str
    credits: int
    subjects: Sequence[Subject]

    def __post_init__(self) -> None:
        if self.credits <= 0 or not self.subjects:
            raise ValueError(f"{self.code}: a unit needs credits and at least one subject")


@dataclass(frozen=True)
class UnitResult:
    average: Average
    credits: int
    status: UnitStatus


@dataclass(frozen=True)
class SemesterReport:
    units: Mapping[str, UnitResult]
    average: Average
    credits: int
    blocked_by: tuple[str, ...]  # units under the eliminatory mark


def semester_report(
    units: Sequence[Unit], policy: LmdPolicy, resits: Mapping[str, Decimal] | None = None
) -> SemesterReport:
    """`resits` maps a subject code to its resit mark."""
    resits = resits or {}
    unknown = resits.keys() - {s.code for u in units for s in u.subjects}
    if unknown:
        raise ValueError(f"resit for unknown subject: {', '.join(sorted(unknown))}")
    if any(not 0 <= mark <= policy.marks.scale for mark in resits.values()):
        raise ValueError("resit mark outside the scale")

    averages = {}
    for unit in units:
        parts = []
        for subject in unit.subjects:
            first = subject_average(subject, policy.marks)
            final = apply_resit(first, resits.get(subject.code), policy.resit, policy.pass_mark)
            parts.append((final, subject.coefficient))
        averages[unit.code] = weighted_average(parts, policy.marks)

    overall = weighted_average(
        [(averages[u.code], Decimal(u.credits)) for u in units], policy.marks
    )
    blocked_by = tuple(
        code
        for code, avg in averages.items()
        if policy.eliminatory_mark is not None
        and avg.complete
        and avg.value < policy.eliminatory_mark
    )
    compensates = (
        policy.compensation
        and overall.complete
        and overall.value >= policy.compensation_mark
        and not blocked_by
    )

    def status(avg: Average) -> UnitStatus:
        if not avg.complete:
            return UnitStatus.PENDING
        if avg.value >= policy.pass_mark:
            return UnitStatus.VALIDATED
        return UnitStatus.COMPENSATED if compensates else UnitStatus.FAILED

    results = {
        u.code: UnitResult(averages[u.code], u.credits, status(averages[u.code])) for u in units
    }
    earned = (UnitStatus.VALIDATED, UnitStatus.COMPENSATED)
    credits = sum(r.credits for r in results.values() if r.status in earned)
    return SemesterReport(results, overall, credits, blocked_by)
