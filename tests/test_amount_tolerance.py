import datetime
from decimal import Decimal

import pytest
from hypothesis import given
from hypothesis import strategies as st

from reconkit import (
    AmountAndDate,
    AmountTolerance,
    Direction,
    ExactReference,
    Reconciler,
    Transaction,
)

BASE = datetime.date(2026, 11, 3)


def make(**overrides):
    data = {
        "id": "T1",
        "date": BASE,
        "amount": Decimal("100.50"),
        "currency": "AZN",
        "direction": Direction.DEBIT,
        "reference": "",
    }
    data.update(overrides)
    return Transaction(**data)


def days(n):
    return BASE + datetime.timedelta(days=n)


def test_matches_within_tolerance():
    left = make(id="L1")
    right = make(id="R1", amount=Decimal("100.47"))
    match = AmountTolerance("0.05").find_match(left, [right])
    assert match is not None
    assert match.right.id == "R1"
    assert match.confidence < 0.9


def test_boundary_is_inclusive():
    left = make(id="L1")
    right = make(id="R1", amount=Decimal("100.55"))
    assert AmountTolerance("0.05").find_match(left, [right]) is not None


def test_over_tolerance_does_not_match():
    left = make(id="L1")
    right = make(id="R1", amount=Decimal("100.56"))
    assert AmountTolerance("0.05").find_match(left, [right]) is None


def test_outside_date_window_does_not_match():
    left = make(id="L1")
    right = make(id="R1", amount=Decimal("100.49"), date=days(3))
    assert AmountTolerance("0.05", day_window=2).find_match(left, [right]) is None


def test_closest_amount_wins():
    left = make(id="L1")
    near = make(id="R1", amount=Decimal("100.48"))
    far = make(id="R2", amount=Decimal("100.53"))
    match = AmountTolerance("0.05").find_match(left, [far, near])
    assert match is not None
    assert match.right.id == "R1"


def test_tie_is_left_unmatched():
    left = make(id="L1")
    a = make(id="R1", amount=Decimal("100.48"))
    b = make(id="R2", amount=Decimal("100.52"))
    assert AmountTolerance("0.05").find_match(left, [a, b]) is None


def test_float_max_diff_is_rejected():
    with pytest.raises(TypeError):
        AmountTolerance(0.05)


def test_negative_max_diff_is_rejected():
    with pytest.raises(ValueError):
        AmountTolerance("-0.01")


def test_full_chain_resolves_amount_break():
    left = [make(id="L1", reference="PAY-2", amount=Decimal("250.75"))]
    right = [make(id="S1", reference="PAY-2", amount=Decimal("250.70"))]

    result = Reconciler(
        [ExactReference(), AmountAndDate(2), AmountTolerance("0.05")]
    ).run(left, right)

    assert result.summary["matched"] == 1
    assert result.matched[0].rule == "amount_tolerance"


@given(st.integers(min_value=-5, max_value=5))
def test_any_difference_within_limit_matches(cents):
    left = make(id="L1")
    right = make(id="R1", amount=Decimal("100.50") + Decimal(cents) / 100)
    assert AmountTolerance("0.05").find_match(left, [right]) is not None