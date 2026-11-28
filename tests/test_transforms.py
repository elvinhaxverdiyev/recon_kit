import datetime
from decimal import Decimal

from reconkit import (
    Direction,
    ExactReference,
    Reconciler,
    Transaction,
    invert_directions,
)

D = datetime.date(2026, 11, 3)


def tx(tx_id, direction, reference="PAY-1"):
    return Transaction(tx_id, D, Decimal("100.00"), "AZN", direction, reference)


def test_direction_is_flipped_and_other_fields_are_kept():
    original = tx("S1", Direction.CREDIT)

    flipped = invert_directions([original])[0]

    assert flipped.direction == Direction.DEBIT
    assert flipped.id == original.id
    assert flipped.amount == original.amount
    assert flipped.reference == original.reference


def test_input_is_not_modified():
    original = [tx("S1", Direction.CREDIT)]

    invert_directions(original)

    assert original[0].direction == Direction.CREDIT


def test_double_inversion_is_identity():
    original = [tx("S1", Direction.CREDIT), tx("S2", Direction.DEBIT)]

    assert invert_directions(invert_directions(original)) == original


def test_mirror_statement_matches_only_after_inversion():
    ledger = [tx("L1", Direction.DEBIT)]
    statement = [tx("S1", Direction.CREDIT)]  # bankın gözü ilə: kredit
    reconciler = Reconciler([ExactReference()])

    assert reconciler.run(ledger, statement).summary["matched"] == 0
    assert (
        reconciler.run(ledger, invert_directions(statement)).summary["matched"] == 1
    )