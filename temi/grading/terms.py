"""Term reports for primary and secondary schools."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal

from temi.grading.marks import Average, MarkRules, Subject, subject_average, weighted_average


@dataclass(frozen=True)
class TermReport:
    subjects: Mapping[str, Average]
    average: Average
    rank: int | None  # None until every mark is in


def class_reports(
    pupils: Mapping[str, Sequence[Subject]], rules: MarkRules
) -> dict[str, TermReport]:
    """Pupils with the same average share a rank: 1, 1, 3."""
    subjects = {
        pupil: {s.code: subject_average(s, rules) for s in items} for pupil, items in pupils.items()
    }
    averages = {
        pupil: weighted_average([(subjects[pupil][s.code], s.coefficient) for s in items], rules)
        for pupil, items in pupils.items()
    }
    final: list[Decimal] = [
        a.value for a in averages.values() if a.complete and a.value is not None
    ]
    return {
        pupil: TermReport(
            subjects[pupil],
            avg,
            1 + sum(v > avg.value for v in final)
            if avg.complete and avg.value is not None
            else None,
        )
        for pupil, avg in averages.items()
    }
