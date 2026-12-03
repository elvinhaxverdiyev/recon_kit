import datetime
from decimal import Decimal

from reconkit import (
    Direction,
    ExactReference,
    Reconciler,
    Transaction,
)
from reconkit.rules import normalize_reference


def tx(id, reference, amount="50", direction=Direction.DEBIT):
    return Transaction(
        id=id,
        date=datetime.date(2026, 1, 10),
        amount=Decimal(amount),
        currency="AZN",
        direction=direction,
        reference=reference,
    )


def test_normalize_reference_basic():
    assert normalize_reference("  INV-001  ") == "inv-001"
    assert normalize_reference("INV   001") == "inv 001"


def test_normalize_reference_ignore_separators():
    for variant in ("INV-001", "inv 001", "Inv_001", "inv.001", "INV/001"):
        assert (
            normalize_reference(variant, ignore_separators=True) == "inv001"
        )


def test_case_and_whitespace_insensitive_by_default():
    match = ExactReference().find_match(
        tx("L1", "inv-1"), [tx("S1", "  INV-1 ")]
    )

    assert match is not None
    assert match.confidence == 0.95
    assert "normallaşdırma" in match.reason


def test_identical_reference_keeps_full_confidence():
    match = ExactReference().find_match(tx("L1", "INV-1"), [tx("S1", "INV-1")])

    assert match is not None
    assert match.confidence == 1.0


def test_normalization_can_be_disabled():
    rule = ExactReference(normalize=False)

    assert rule.find_match(tx("L1", "inv-1"), [tx("S1", "INV-1")]) is None


def test_separators_differ_by_default_but_match_when_ignored():
    left, right = tx("L1", "INV-001"), tx("S1", "INV 001")

    assert ExactReference().find_match(left, [right]) is None
    assert (
        ExactReference(ignore_separators=True).find_match(left, [right])
        is not None
    )


def test_blank_reference_after_normalization_never_matches():
    assert ExactReference().find_match(tx("L1", "   "), [tx("S1", "   ")]) is None
    assert (
        ExactReference(ignore_separators=True).find_match(
            tx("L1", "---"), [tx("S1", "---")]
        )
        is None
    )


def test_amount_still_must_match():
    assert (
        ExactReference().find_match(tx("L1", "A"), [tx("S1", "a", "51")])
        is None
    )


def test_reconciler_uses_normalized_reference():
    result = Reconciler([ExactReference()]).run(
        [tx("L1", "inv-1")], [tx("S1", "INV-1")]
    )

    assert result.summary["matched"] == 1