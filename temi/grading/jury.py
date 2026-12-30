"""What a rule change would do, before the jury votes."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from temi.grading.lmd import LmdPolicy, Unit, semester_report


@dataclass(frozen=True)
class CreditChange:
    student: str
    before: int
    after: int


def simulate(
    students: Mapping[str, Sequence[Unit]], current: LmdPolicy, proposed: LmdPolicy
) -> list[CreditChange]:
    """Only the students whose credits would change. Nothing is saved."""
    changes = []
    for student, units in students.items():
        before = semester_report(units, current).credits
        after = semester_report(units, proposed).credits
        if before != after:
            changes.append(CreditChange(student, before, after))
    return changes
