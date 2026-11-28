import datetime
from decimal import Decimal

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

BASE = datetime.date(2026, 11, 1)

raw_tx = st.tuples(
    st.integers(min_value=1, max_value=500),  # məbləğ qəpiklə
    st.integers(min_value=0, max_value=5),  # tarix fərqi (gün)
    st.sampled_from(["AZN", "USD"]),
    st.sampled_from(list(Direction)),
    st.sampled_from(["", "A", "B", "C"]),  # reference
)

raw_lists = st.lists(raw_tx, max_size=15)


def build(prefix, raws):
    return [
        Transaction(
            id=f"{prefix}{i}",
            date=BASE + datetime.timedelta(days=day),
            amount=Decimal(cents) / 100,
            currency=currency,
            direction=direction,
            reference=reference,
        )
        for i, (cents, day, currency, direction, reference) in enumerate(raws)
    ]


def make_reconciler():
    return Reconciler([ExactReference(), AmountAndDate(2), AmountTolerance("0.05")])


@given(raw_lists, raw_lists)
def test_no_transaction_is_lost_or_duplicated(left_raw, right_raw):
    left = build("L", left_raw)
    right = build("R", right_raw)

    result = make_reconciler().run(left, right)

    left_ids = [m.left.id for m in result.matched] + [
        t.id for t in result.unmatched_left
    ]
    right_ids = [m.right.id for m in result.matched] + [
        t.id for t in result.unmatched_right
    ]
    assert sorted(left_ids) == sorted(t.id for t in left)
    assert sorted(right_ids) == sorted(t.id for t in right)


@given(raw_lists, raw_lists)
def test_every_match_is_plausible(left_raw, right_raw):
    result = make_reconciler().run(build("L", left_raw), build("R", right_raw))

    for match in result.matched:
        assert match.left.currency == match.right.currency
        assert abs(match.left.amount - match.right.amount) <= Decimal("0.05")
        assert 0 < match.confidence <= 1


@given(raw_lists, raw_lists)
def test_result_is_deterministic(left_raw, right_raw):
    left = build("L", left_raw)
    right = build("R", right_raw)
    reconciler = make_reconciler()

    assert reconciler.run(left, right) == reconciler.run(left, right)


@given(raw_lists, raw_lists)
def test_inputs_are_not_modified(left_raw, right_raw):
    left = build("L", left_raw)
    right = build("R", right_raw)
    left_before, right_before = list(left), list(right)

    make_reconciler().run(left, right)

    assert left == left_before
    assert right == right_before

@given(raw_lists, raw_lists)
def test_matches_never_cross_directions(left_raw, right_raw):
    result = make_reconciler().run(build("L", left_raw), build("R", right_raw))

    for match in result.matched:
        assert match.left.direction == match.right.direction