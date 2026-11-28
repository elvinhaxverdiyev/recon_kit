import datetime
from decimal import Decimal

import pytest

from reconkit import Direction, ExactReference, Reconciler, Transaction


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


def test_all_matched():
    left = [make(id="L1", reference="A"), make(id="L2", reference="B")]
    right = [make(id="R2", reference="B"), make(id="R1", reference="A")]

    result = Reconciler([ExactReference()]).run(left, right)

    assert result.summary == {
        "matched": 2,
        "unmatched_left": 0,
        "unmatched_right": 0,
    }


def test_unmatched_on_both_sides():
    left = [make(id="L1", reference="A"), make(id="L2", reference="X")]
    right = [make(id="R1", reference="A"), make(id="R3", reference="Y")]

    result = Reconciler([ExactReference()]).run(left, right)

    assert result.summary["matched"] == 1
    assert [t.id for t in result.unmatched_left] == ["L2"]
    assert [t.id for t in result.unmatched_right] == ["R3"]


def test_right_row_is_used_only_once():
    left = [make(id="L1"), make(id="L2")]  # eyni reference və məbləğ
    right = [make(id="R1")]

    result = Reconciler([ExactReference()]).run(left, right)

    assert result.summary["matched"] == 1
    assert len(result.unmatched_left) == 1


def test_input_lists_are_not_modified():
    left = [make(id="L1")]
    right = [make(id="R1")]

    Reconciler([ExactReference()]).run(left, right)

    assert len(left) == 1
    assert len(right) == 1


def test_reconciler_requires_rules():
    with pytest.raises(ValueError):
        Reconciler([])