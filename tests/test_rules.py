import datetime
from datetime import timedelta
from decimal import Decimal

from reconkit.models import Direction, Transaction
from reconkit.rules import (
    AmountAndDate,
    AmountTolerance,
    ExactReference,
)


def make(**overrides):
    data = {
        "id": "T1",
        "date": datetime.date(2026, 11, 3),
        "amount": Decimal("100.50"),
        "currency": "AZN",
        "direction": Direction.DEBIT,
        "reference": "REF-001",
    }
    data.update(overrides)
    return Transaction(**data)


def test_exact_reference_matches():
    left = make(id="L1")
    right = make(id="R1")

    match = ExactReference().find_match(left, [right])

    assert match is not None
    assert match.right.id == "R1"
    assert match.confidence == 1.0


def test_different_amount_does_not_match():
    left = make(id="L1")
    right = make(id="R1", amount=Decimal("100.51"))

    assert ExactReference().find_match(left, [right]) is None


def test_different_currency_does_not_match():
    left = make(id="L1")
    right = make(id="R1", currency="USD")

    assert ExactReference().find_match(left, [right]) is None


def test_empty_reference_never_matches():
    left = make(id="L1", reference="")
    right = make(id="R1", reference="")

    assert ExactReference().find_match(left, [right]) is None


def test_exact_reference_requires_same_direction():
    left = make(id="L1")
    right = make(id="R1", direction=Direction.CREDIT)

    assert ExactReference().find_match(left, [right]) is None


def test_exact_reference_rejects_ambiguous_candidates():
    left = make(id="L1")
    right1 = make(id="R1")
    right2 = make(id="R2")

    match = ExactReference().find_match(left, [right1, right2])

    assert match is None


def test_amount_and_date_confidence():
    left = make(id="L1")
    right = make(id="R1", date=left.date)

    match = AmountAndDate(day_window=2).find_match(left, [right])

    assert match is not None
    assert match.confidence == 0.9


def test_amount_and_date_confidence_at_max_day_window():
    left = make(id="L1")
    right = make(id="R1", date=left.date + timedelta(days=2))

    match = AmountAndDate(day_window=2).find_match(left, [right])

    assert match is not None
    assert match.confidence == 0.5


def test_amount_tolerance_confidence():
    left = make(id="L1", amount=Decimal("100.00"))
    right = make(
        id="R1",
        amount=Decimal("100.50"),
        date=left.date,
    )

    match = AmountTolerance(
        max_diff=Decimal("1.00"),
        day_window=2,
    ).find_match(left, [right])

    assert match is not None
    assert match.confidence == 0.6


def test_amount_tolerance_confidence_at_both_limits():
    left = make(id="L1", amount=Decimal("100.00"))
    right = make(
        id="R1",
        amount=Decimal("101.00"),
        date=left.date + timedelta(days=2),
    )

    match = AmountTolerance(
        max_diff=Decimal("1.00"),
        day_window=2,
    ).find_match(left, [right])

    assert match is not None
    assert match.confidence == 0.3
