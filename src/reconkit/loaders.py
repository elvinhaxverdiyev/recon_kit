import csv
import datetime
from collections.abc import Mapping
from decimal import Decimal, InvalidOperation
from pathlib import Path

from .models import Direction, Transaction


class CsvFormatError(ValueError):
    """CSV faylında format və ya məlumat xətası."""


_REQUIRED = ("date", "amount")
_OPTIONAL = ("id", "currency", "direction", "reference", "description")

_DIRECTIONS = {
    "debit": Direction.DEBIT,
    "dr": Direction.DEBIT,
    "d": Direction.DEBIT,
    "credit": Direction.CREDIT,
    "cr": Direction.CREDIT,
    "c": Direction.CREDIT,
}


def _parse_amount(
    raw: str, decimal_separator: str, thousands_separator: str | None
) -> Decimal:
    text = raw.replace("\u00a0", "").replace(" ", "")
    if thousands_separator:
        text = text.replace(thousands_separator, "")
    if decimal_separator != ".":
        text = text.replace(decimal_separator, ".")
    try:
        value = Decimal(text)
    except InvalidOperation:
        raise ValueError(f"məbləğ oxunmadı: {raw!r}") from None
    # Decimal("NaN") və Decimal("Infinity") də etibarlı Decimal-dır
    if not value.is_finite():
        raise ValueError(f"məbləğ sonlu ədəd olmalıdır: {raw!r}")
    return value


def _parse_direction(raw: str) -> Direction:
    try:
        return _DIRECTIONS[raw.lower()]
    except KeyError:
        raise ValueError(f"istiqamət tanınmadı: {raw!r}") from None


def _cell(row: Mapping[str | None, object], header: str) -> str:
    value = row.get(header)
    return value.strip() if isinstance(value, str) else ""


def load_csv(
    path: str | Path,
    *,
    columns: Mapping[str, str] | None = None,
    date_format: str = "%Y-%m-%d",
    delimiter: str = ",",
    encoding: str = "utf-8-sig",
    decimal_separator: str = ".",
    thousands_separator: str | None = None,
    default_currency: str | None = None,
    id_prefix: str = "row-",
) -> list[Transaction]:
    """CSV faylını Transaction siyahısına çevirir.

    columns: {"id": "No", "date": "Tarix", ...} kimi sütun adı xəritəsi.
    Verilməyən sahələr üçün sahənin öz adı (id, date, amount, ...) axtarılır.
    """
    mapping = {name: name for name in (*_REQUIRED, *_OPTIONAL)}
    if columns:
        unknown = set(columns) - set(mapping)
        if unknown:
            raise ValueError(f"naməlum sahələr: {sorted(unknown)}")
        mapping.update(columns)

    transactions: list[Transaction] = []
    seen_ids: set[str] = set()

    with Path(path).open(newline="", encoding=encoding) as file:
        reader = csv.DictReader(file, delimiter=delimiter)
        headers = [h.strip() for h in (reader.fieldnames or [])]
        reader.fieldnames = headers

        missing = [mapping[f] for f in _REQUIRED if mapping[f] not in headers]
        if missing:
            raise CsvFormatError(f"CSV-də tələb olunan sütun tapılmadı: {missing}")

        has_id = mapping["id"] in headers
        has_currency = mapping["currency"] in headers
        has_direction = mapping["direction"] in headers

        if not has_currency and not default_currency:
            raise CsvFormatError(
                "valyuta sütunu yoxdur, default_currency verilməlidir"
            )

        for line_no, row in enumerate(reader, start=2):
            values = [v for key, v in row.items() if key is not None]
            if not any((v or "").strip() for v in values):
                continue  # boş sətir

            try:
                amount = _parse_amount(
                    _cell(row, mapping["amount"]),
                    decimal_separator,
                    thousands_separator,
                )
                if has_direction:
                    direction = _parse_direction(_cell(row, mapping["direction"]))
                else:
                    direction = Direction.DEBIT if amount < 0 else Direction.CREDIT
                    amount = abs(amount)

                currency = (
                    _cell(row, mapping["currency"])
                    if has_currency
                    else (default_currency or "")
                )
                if not currency:
                    raise ValueError("valyuta boşdur")

                tx_id = (
                    _cell(row, mapping["id"]) if has_id else ""
                ) or f"{id_prefix}{line_no}"
                if tx_id in seen_ids:
                    raise ValueError(f"təkrarlanan id: {tx_id!r}")

                tx_date = datetime.datetime.strptime(
                    _cell(row, mapping["date"]), date_format
                ).date()

                transaction = Transaction(
                    id=tx_id,
                    date=tx_date,
                    amount=amount,
                    currency=currency,
                    direction=direction,
                    reference=_cell(row, mapping["reference"]),
                    description=_cell(row, mapping["description"]),
                )
            except ValueError as exc:
                raise CsvFormatError(f"sətir {line_no}: {exc}") from exc

            seen_ids.add(tx_id)
            transactions.append(transaction)

    return transactions