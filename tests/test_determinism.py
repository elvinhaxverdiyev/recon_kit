import datetime
import random
from decimal import Decimal

from reconkit import (
    AmountAndDate,
    AmountTolerance,
    Direction,
    ExactReference,
    Reconciler,
    Transaction,
)


def tx(id, day, amount, reference="", direction=Direction.DEBIT):
    return Transaction(
        id=id,
        date=datetime.date(2026, 1, day),
        amount=Decimal(amount),
        currency="AZN",
        direction=direction,
        reference=reference,
    )


def pairs(result):
    return sorted((m.left.id, m.right.id) for m in result.matched)


def test_tolerance_picks_closest_regardless_of_ledger_order():
    ledger = [tx("L1", 10, "100.00"), tx("L2", 10, "100.04")]
    statement = [tx("S1", 10, "100.03")]
    rules = [AmountTolerance("0.05", day_window=2)]

    forward = Reconciler(rules).run(ledger, statement)
    backward = Reconciler(rules).run(ledger[::-1], statement)

    assert pairs(forward) == pairs(backward) == [("L2", "S1")]
    assert [t.id for t in forward.unmatched_left] == ["L1"]


def test_identical_duplicates_match_by_id_order_not_input_order():
    ledger = [tx("L2", 10, "100"), tx("L1", 10, "100")]
    statement = [tx("S1", 10, "100")]

    result = Reconciler([AmountAndDate()]).run(ledger, statement)

    assert pairs(result) == [("L1", "S1")]
    assert [t.id for t in result.unmatched_left] == ["L2"]


def test_truly_ambiguous_pair_is_not_matched():
    # L1 eyni dərəcədə S1 və S2-yə uyğundur, S1/S2 fərqli tarixlidir.
    ledger = [tx("L1", 10, "100")]
    statement = [tx("S1", 9, "100"), tx("S2", 11, "100")]

    result = Reconciler([AmountAndDate()]).run(ledger, statement)

    assert result.summary["matched"] == 0


def test_closer_date_wins_across_ledger_rows():
    ledger = [tx("L1", 10, "100"), tx("L2", 11, "100")]
    statement = [tx("S1", 11, "100")]

    result = Reconciler([AmountAndDate()]).run(ledger, statement)

    assert pairs(result) == [("L2", "S1")]


def test_identical_duplicate_statement_rows_leave_extra_as_break():
    ledger = [tx("L1", 10, "50", "INV1")]
    statement = [tx("S2", 10, "50", "INV1"), tx("S1", 10, "50", "INV1")]

    result = Reconciler([ExactReference()]).run(ledger, statement)

    assert pairs(result) == [("L1", "S1")]
    assert [t.id for t in result.unmatched_right] == ["S2"]


def test_exact_reference_with_different_candidates_stays_ambiguous():
    ledger = [tx("L1", 10, "50", "INV1")]
    statement = [tx("S1", 9, "50", "INV1"), tx("S2", 11, "50", "INV1")]

    result = Reconciler([ExactReference()]).run(ledger, statement)

    assert result.summary["matched"] == 0


def random_batch(rng, prefix, size):
    items = []
    for n in range(size):
        items.append(
            tx(
                f"{prefix}{n}",
                rng.randint(1, 6),
                f"{rng.randint(100, 103) / 100:.2f}",
                rng.choice(["", "A", "B"]),
                rng.choice(list(Direction)),
            )
        )
    return items


def test_result_independent_of_input_order():
    rules = [
        ExactReference(),
        AmountAndDate(2),
        AmountTolerance("0.02", 2),
    ]

    for seed in range(500):
        rng = random.Random(seed)
        left = random_batch(rng, "L", rng.randint(0, 8))
        right = random_batch(rng, "S", rng.randint(0, 8))

        base = Reconciler(rules).run(left, right)

        shuffled_left, shuffled_right = left[:], right[:]
        rng.shuffle(shuffled_left)
        rng.shuffle(shuffled_right)
        other = Reconciler(rules).run(shuffled_left, shuffled_right)

        assert pairs(base) == pairs(other), f"seed={seed}"
        assert sorted(t.id for t in base.unmatched_left) == sorted(
            t.id for t in other.unmatched_left
        ), f"seed={seed}"
        assert sorted(t.id for t in base.unmatched_right) == sorted(
            t.id for t in other.unmatched_right
        ), f"seed={seed}"
