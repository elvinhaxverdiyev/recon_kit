
import csv
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path

from .models import Transaction
from .rules import Match

# Excel və digər cədvəl proqramlarında formula kimi işləyə bilən
# simvollar.
_FORMULA_PREFIXES = ("=", "+", "-", "@")

# Yalnız sərbəst mətn sahələri təmizlənir.
# Məbləğ fərqi "-0.05" kimi rəqəmsal sahələr dəyişdirilmir.
TEXT_FIELDS = frozenset(
    {
        "id",
        "reference",
        "description",
        "left_id",
        "right_id",
        "reason",
        "currency",
        "rule",
    }
)

BREAK_FIELDS = (
    "side",
    "id",
    "date",
    "amount",
    "currency",
    "direction",
    "reference",
    "description",
)

MATCH_FIELDS = (
    "left_id",
    "right_id",
    "currency",
    "left_amount",
    "right_amount",
    "difference",
    "left_date",
    "right_date",
    "rule",
    "confidence",
    "reason",
)


def neutralize_formula(value: str) -> str:
    """CSV mətn sahələrində formula injection riskini azaldır."""
    if not value:
        return value

    # Əvvəldəki boşluq və idarəetmə simvollarını nəzərə alırıq.
    # Beləliklə, məsələn, '\\n=1+1' və '  =1+1' də yoxlanılır.
    stripped = value.lstrip()

    if stripped.startswith(_FORMULA_PREFIXES):
        return "'" + value

    return value


def transaction_to_dict(tx: Transaction) -> dict[str, str]:
    return {
        "id": tx.id,
        "date": tx.date.isoformat(),
        "amount": str(tx.amount),
        "currency": tx.currency,
        "direction": tx.direction.value,
        "reference": tx.reference,
        "description": tx.description,
    }


def match_to_dict(match: Match) -> dict[str, object]:
    return {
        "left": transaction_to_dict(match.left),
        "right": transaction_to_dict(match.right),
        "rule": match.rule,
        "confidence": match.confidence,
        "reason": match.reason,
    }


def match_to_row(match: Match) -> dict[str, str]:
    return {
        "left_id": match.left.id,
        "right_id": match.right.id,
        "currency": match.left.currency,
        "left_amount": str(match.left.amount),
        "right_amount": str(match.right.amount),
        "difference": str(match.right.amount - match.left.amount),
        "left_date": match.left.date.isoformat(),
        "right_date": match.right.date.isoformat(),
        "rule": match.rule,
        "confidence": f"{match.confidence:.2f}",
        "reason": match.reason,
    }


def write_csv(
    path: str | Path,
    fieldnames: Sequence[str],
    rows: Iterable[Mapping[str, str]],
    delimiter: str = ",",
) -> None:
    if len(delimiter) != 1:
        raise ValueError("delimiter bir simvoldan ibarət olmalıdır")

    with Path(path).open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames,
            delimiter=delimiter,
        )
        writer.writeheader()

        for row in rows:
            writer.writerow(
                {
                    key: (
                        neutralize_formula(value)
                        if key in TEXT_FIELDS and isinstance(value, str)
                        else value
                    )
                    for key, value in row.items()
                }
            )
