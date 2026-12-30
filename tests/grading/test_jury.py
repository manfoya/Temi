from dataclasses import replace
from decimal import Decimal as D

from temi.grading.jury import CreditChange, simulate
from temi.grading.lmd import LmdPolicy
from tests.grading.test_lmd import unit


def test_lists_only_the_students_affected():
    students = {
        "Codjo": [unit("STAT", D(12)), unit("ECO", D(7))],  # 9.50 overall
        "Aïcha": [unit("STAT", D(15)), unit("ECO", D(14))],
        "Fémi": [unit("STAT", D(6)), unit("ECO", D(5))],
    }
    current = LmdPolicy()
    proposed = replace(current, compensation_mark=D("9.5"))
    assert simulate(students, current, proposed) == [CreditChange("Codjo", 6, 12)]
