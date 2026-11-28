import datetime
from dataclasses import FrozenInstanceError
from decimal import Decimal

import pytest
from hypothesis import given
from hypothesis import strategies as st

from reconkit.models import Direction, Transaction


def make(**overrides):
    data = {
        "id": "T1",
        "date": datetime.date(2026, 11, 3),
        "amount": Decimal("100.50"),
        "currency": "azn",
        "direction": Direction.DEBIT,
    }
    data.update(overrides)
    return Transaction(**data)


def test_currency_is_uppercased():
    assert make().currency == "AZN"


def test_float_amount_is_rejected():
    with pytest.raises(TypeError):
        make(amount=100.5)


def test_non_positive_amount_is_rejected():
    with pytest.raises(ValueError):
        make(amount=Decimal(0))


def test_transaction_is_immutable():
    tx = make()
    with pytest.raises(FrozenInstanceError):
        tx.amount = Decimal(1)

@given(st.decimals(min_value=Decimal("0.01"), max_value=Decimal(1000000), places=2))
def test_any_positive_decimal_is_accepted(amount):
    assert make(amount=amount).amount == amount