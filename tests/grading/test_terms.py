from decimal import Decimal as D

from temi.grading.marks import MarkRules, Subject
from temi.grading.terms import class_reports


def pupil(maths, french):
    return [
        Subject("MATH", D(3), {"compo": D(1)}, {"compo": [maths]}),
        Subject("FR", D(1), {"compo": D(1)}, {"compo": [french]}),
    ]


def test_average_uses_coefficients():
    reports = class_reports({"Aïcha": pupil(D(16), D(8))}, MarkRules())
    assert reports["Aïcha"].average.value == D("14.00")


def test_equal_averages_share_a_rank():
    reports = class_reports(
        {"A": pupil(D(15), D(15)), "B": pupil(D(15), D(15)), "C": pupil(D(9), D(9))}, MarkRules()
    )
    assert [reports[name].rank for name in "ABC"] == [1, 1, 3]


def test_pupil_with_a_missing_mark_is_not_ranked():
    reports = class_reports({"A": pupil(D(15), None), "B": pupil(D(9), D(9))}, MarkRules())
    assert (reports["A"].rank, reports["B"].rank) == (None, 1)
