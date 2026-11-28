import datetime
from decimal import Decimal

from reconkit.models import Direction, Transaction
from reconkit.rules import ExactReference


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