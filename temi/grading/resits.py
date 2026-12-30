"""How a resit mark changes a subject average."""

from decimal import Decimal
from enum import StrEnum

from temi.grading.marks import Average


class ResitRule(StrEnum):
    BEST = "best"
    REPLACE = "replace"
    CAPPED = "capped"  # best of both, but the resit is worth the pass mark at most


def apply_resit(
    average: Average, resit: Decimal | None, rule: ResitRule, pass_mark: Decimal
) -> Average:
    if resit is None:
        return average
    if rule is ResitRule.REPLACE or average.value is None:
        value = min(resit, pass_mark) if rule is ResitRule.CAPPED else resit
        return Average(value, True)
    if rule is ResitRule.CAPPED:
        resit = min(resit, pass_mark)
    return Average(max(average.value, resit), average.complete)
