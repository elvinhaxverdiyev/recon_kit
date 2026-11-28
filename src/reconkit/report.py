import csv
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path

from .models import Transaction
from .rules import Match

# Excel bu simvollarla başlayan xanaları formula kimi icra edə bilər
_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")

# yalnız sərbəst mətn sahələri təmizlənir (məbləğ fərqi "-0.05" toxunulmaz qalır)
TEXT_FIELDS = frozenset(
    {"id", "reference", "description", "left_id", "right_id", "reason"}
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
    if value.startswith(_FORMULA_PREFIXES):
        return "'" + value
    return value


def transaction_to_dict(tx: Transaction) -> dict[str, str]:
    return {
        "id": tx.id,
        "date": tx.date.isoformat(),
        "amount": str(tx.amount),  # float yox, dəqiqliyi qorumaq üçün sətir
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
    # utf-8-sig: Excel Azərbaycan hərflərini (ə, ı, ş) düzgün oxusun
    with Path(path).open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames, delimiter=delimiter)
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    key: neutralize_formula(value) if key in TEXT_FIELDS else value
                    for key, value in row.items()
                }
            )