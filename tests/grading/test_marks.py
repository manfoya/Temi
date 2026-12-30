from decimal import Decimal as D

import pytest

from temi.grading.marks import MarkRules, MissingMark, Subject, subject_average

WEIGHTS = {"devoir": D("0.4"), "examen": D("0.6")}


def subject(**marks):
    return Subject("MATH", D(1), WEIGHTS, marks)


def test_weights_each_kind():
    result = subject_average(subject(devoir=[D(12), D(16)], examen=[D(10)]), MarkRules())
    assert (result.value, result.complete) == (D("11.60"), True)


def test_pending_exam_does_not_count_as_zero():
    result = subject_average(subject(devoir=[D(16)]), MarkRules())
    assert (result.value, result.complete) == (D("16.00"), False)


def test_school_can_count_missing_marks_as_zero():
    rules = MarkRules(missing=MissingMark.ZERO)
    result = subject_average(subject(devoir=[D(16)]), rules)
    assert (result.value, result.complete) == (D("6.40"), True)


def test_nothing_marked_gives_no_average():
    assert subject_average(subject(), MarkRules()).value is None


def test_rounds_half_up():
    result = subject_average(subject(devoir=[D("9.995")], examen=[D("9.995")]), MarkRules())
    assert result.value == D("10.00")


def test_rejects_a_kind_without_weight():
    with pytest.raises(ValueError, match="projet"):
        subject(projet=[D(20)])


def test_rejects_a_mark_above_the_scale():
    with pytest.raises(ValueError, match="outside"):
        subject_average(subject(devoir=[D(25)]), MarkRules())
