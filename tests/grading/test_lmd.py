from decimal import Decimal as D

import pytest

from temi.grading.lmd import LmdPolicy, Unit, UnitStatus, semester_report
from temi.grading.marks import Subject
from temi.grading.resits import ResitRule


def unit(code, mark, credits=6):
    return Unit(code, credits, [Subject(f"{code}1", D(1), {"examen": D(1)}, {"examen": [mark]})])


def statuses(report):
    return [r.status for r in report.units.values()]


STUDENT = [unit("STAT", D(14)), unit("ECO", D(7))]


def test_same_marks_two_schools_two_decisions():
    flexible = semester_report(STUDENT, LmdPolicy())
    strict = semester_report(STUDENT, LmdPolicy(compensation=False))
    assert statuses(flexible) == [UnitStatus.VALIDATED, UnitStatus.COMPENSATED]
    assert statuses(strict) == [UnitStatus.VALIDATED, UnitStatus.FAILED]
    assert (flexible.credits, strict.credits) == (12, 6)


def test_eliminatory_mark_blocks_compensation_and_says_why():
    report = semester_report(STUDENT, LmdPolicy(eliminatory_mark=D(8)))
    assert report.credits == 6
    assert report.blocked_by == ("ECO",)


def test_no_compensation_while_a_mark_is_missing():
    report = semester_report([*STUDENT, unit("INFO", None)], LmdPolicy())
    assert statuses(report) == [UnitStatus.VALIDATED, UnitStatus.FAILED, UnitStatus.PENDING]


def test_overall_average_is_weighted_by_credits():
    report = semester_report([unit("A", D(16), 2), unit("B", D(10), 4)], LmdPolicy())
    assert report.average.value == D("12.00")


def test_resit_follows_the_school_rule():
    policy = LmdPolicy(compensation=False, resit=ResitRule.CAPPED)
    report = semester_report(STUDENT, policy, resits={"ECO1": D(15)})
    assert report.units["ECO"].average.value == D(10)
    assert report.credits == 12


def test_rejects_a_resit_for_an_unknown_subject():
    with pytest.raises(ValueError, match="unknown"):
        semester_report(STUDENT, LmdPolicy(), resits={"TYPO": D(15)})
