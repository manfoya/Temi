from decimal import Decimal as D

import pytest

from temi.grading.marks import Average
from temi.grading.resits import ResitRule, apply_resit


@pytest.mark.parametrize(
    ("rule", "resit", "expected"),
    [
        (ResitRule.BEST, D(14), D(14)),
        (ResitRule.BEST, D(5), D(8)),
        (ResitRule.REPLACE, D(5), D(5)),
        (ResitRule.CAPPED, D(14), D(10)),
        (ResitRule.CAPPED, D(5), D(8)),
        (ResitRule.BEST, None, D(8)),
    ],
)
def test_resit_rules(rule, resit, expected):
    assert apply_resit(Average(D(8), True), resit, rule, D(10)).value == expected
