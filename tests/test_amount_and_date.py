import datetime
from decimal import Decimal

import pytest

from reconkit import (
    AmountAndDate,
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


def test_matches_within_window_even_with_different_reference():
    left = make(id="L1", reference="A")
    right = make(id="R1", reference="B", date=days(1))
    match = AmountAndDate(day_window=2).find_match(left, [right])
    assert match is not None
    assert match.right.id == "R1"
    assert match.confidence < 1.0


def test_outside_window_does_not_match():
    left = make(id="L1")
    right = make(id="R1", date=days(3))
    assert AmountAndDate(day_window=2).find_match(left, [right]) is None


def test_closest_date_wins():
    left = make(id="L1")
    near = make(id="R1", date=days(1))
    far = make(id="R2", date=days(2))
    match = AmountAndDate(day_window=2).find_match(left, [far, near])
    assert match is not None
    assert match.right.id == "R1"


def test_tie_is_left_unmatched():
    left = make(id="L1")
    a = make(id="R1", date=days(-1))
    b = make(id="R2", date=days(1))
    assert AmountAndDate(day_window=2).find_match(left, [a, b]) is None


def test_different_direction_does_not_match():
    left = make(id="L1")
    right = make(id="R1", direction=Direction.CREDIT)
    assert AmountAndDate().find_match(left, [right]) is None


def test_negative_window_is_rejected():
    with pytest.raises(ValueError):
        AmountAndDate(day_window=-1)


def test_exact_reference_runs_before_amount_and_date():
    left = [
        make(id="L1", reference="A"),
        make(id="L2", amount=Decimal("50.00")),
    ]
    right = [
        make(id="R1", reference="A"),
        make(id="R2", amount=Decimal("50.00"), date=days(1)),
    ]

    result = Reconciler([ExactReference(), AmountAndDate(2)]).run(left, right)

    assert result.summary["matched"] == 2
    assert {m.rule for m in result.matched} == {"exact_reference", "amount_and_date"}