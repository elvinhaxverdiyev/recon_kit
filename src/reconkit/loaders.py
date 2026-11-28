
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

_DEFAULT_MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB
_DEFAULT_MAX_ROWS = 5_000

_DIRECTIONS = {
    "debit": Direction.DEBIT,
    "dr": Direction.DEBIT,
    "d": Direction.DEBIT,
    "credit": Direction.CREDIT,
    "cr": Direction.CREDIT,
    "c": Direction.CREDIT,
}


def _validate_limit(name: str, value: int | None) -> None:
    if value is not None and (
        isinstance(value, bool) or not isinstance(value, int) or value <= 0
    ):
        raise ValueError(f"{name} müsbət tam ədəd və ya None olmalıdır")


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
    max_file_size: int | None = _DEFAULT_MAX_FILE_SIZE,
    max_rows: int | None = _DEFAULT_MAX_ROWS,
) -> list[Transaction]:
    """CSV faylını Transaction siyahısına çevirir.

    columns:
        {"id": "No", "date": "Tarix", ...} kimi sütun adı xəritəsi.

    max_file_size:
        Maksimum fayl ölçüsü (byte). None verilərsə limit yoxdur.

    max_rows:
        Maksimum CSV məlumat sətirlərinin sayı. None verilərsə limit yoxdur.
    """
    _validate_limit("max_file_size", max_file_size)
    _validate_limit("max_rows", max_rows)

    if not isinstance(delimiter, str) or len(delimiter) != 1:
        raise ValueError("delimiter bir simvoldan ibarət olmalıdır")

    if not isinstance(decimal_separator, str) or len(decimal_separator) != 1:
        raise ValueError("decimal_separator bir simvol olmalıdır")

    if thousands_separator is not None and (
        not isinstance(thousands_separator, str)
        or len(thousands_separator) != 1
    ):
        raise ValueError("thousands_separator bir simvol və ya None olmalıdır")

    if thousands_separator == decimal_separator:
        raise ValueError(
            "thousands_separator və decimal_separator fərqli olmalıdır"
        )

    mapping = {name: name for name in (*_REQUIRED, *_OPTIONAL)}

    if columns:
        unknown = set(columns) - set(mapping)
        if unknown:
            raise ValueError(f"naməlum sahələr: {sorted(unknown)}")

        if any(not isinstance(value, str) or not value.strip() for value in columns.values()):
            raise ValueError("sütun adları boş olmayan mətn olmalıdır")

        mapping.update(
            {key: value.strip() for key, value in columns.items()}
        )

    file_path = Path(path)

    try:
        if max_file_size is not None:
            file_size = file_path.stat().st_size

            if file_size > max_file_size:
                raise CsvFormatError(
                    f"CSV faylı maksimum ölçünü keçir: "
                    f"{file_size} byte (limit: {max_file_size} byte)"
                )

        transactions: list[Transaction] = []
        seen_ids: set[str] = set()

        with file_path.open(newline="", encoding=encoding) as file:
            reader = csv.DictReader(file, delimiter=delimiter)

            raw_headers = reader.fieldnames

            if not raw_headers:
                raise CsvFormatError("CSV faylı boşdur və ya başlıq yoxdur")

            headers = [header.strip() for header in raw_headers]

            if any(not header for header in headers):
                raise CsvFormatError("CSV-də boş sütun adı var")

            normalized_headers = [header.casefold() for header in headers]

            if len(normalized_headers) != len(set(normalized_headers)):
                raise CsvFormatError(
                    "CSV-də təkrarlanan sütun adları var"
                )

            reader.fieldnames = headers

            missing = [
                mapping[field]
                for field in _REQUIRED
                if mapping[field] not in headers
            ]

            if missing:
                raise CsvFormatError(
                    f"CSV-də tələb olunan sütun tapılmadı: {missing}"
                )

            has_id = mapping["id"] in headers
            has_currency = mapping["currency"] in headers
            has_direction = mapping["direction"] in headers

            if not has_currency and not default_currency:
                raise CsvFormatError(
                    "valyuta sütunu yoxdur, default_currency verilməlidir"
                )

            for row_count, row in enumerate(reader, start=1):
                line_no = reader.line_num

                if max_rows is not None and row_count > max_rows:
                    raise CsvFormatError(
                        f"CSV maksimum sətir sayını keçir: {max_rows}"
                    )

                # Tamamilə boş sətirləri ötür.
                values = [
                    value
                    for key, value in row.items()
                    if key is not None
                ]

                if not any(
                    isinstance(value, str) and value.strip()
                    for value in values
                ) and None not in row:
                    continue

                # Başlıqlardan artıq sütun varsa, DictReader onları
                # None açarı altında saxlayır.
                if None in row:
                    raise CsvFormatError(
                        f"sətir {line_no}: gözləniləndən artıq sütun var"
                    )

                # Sətirdə başlıqlara uyğun olmayan əskik xanalar varsa,
                # onları qəbul etmirik.
                if any(value is None for value in row.values()):
                    raise CsvFormatError(
                        f"sətir {line_no}: əskik sütun və ya xana var"
                    )

                try:
                    amount = _parse_amount(
                        _cell(row, mapping["amount"]),
                        decimal_separator,
                        thousands_separator,
                    )

                    if has_direction:
                        direction = _parse_direction(
                            _cell(row, mapping["direction"])
                        )
                    else:
                        direction = (
                            Direction.DEBIT
                            if amount < 0
                            else Direction.CREDIT
                        )
                        amount = abs(amount)

                    currency = (
                        _cell(row, mapping["currency"])
                        if has_currency
                        else (default_currency or "")
                    )

                    if not currency:
                        raise ValueError("valyuta boşdur")

                    tx_id = (
                        _cell(row, mapping["id"])
                        if has_id
                        else ""
                    ) or f"{id_prefix}{line_no}"

                    if tx_id in seen_ids:
                        raise ValueError(
                            f"təkrarlanan id: {tx_id!r}"
                        )

                    tx_date = datetime.datetime.strptime(
                        _cell(row, mapping["date"]),
                        date_format,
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
                    raise CsvFormatError(
                        f"sətir {line_no}: {exc}"
                    ) from exc

                seen_ids.add(tx_id)
                transactions.append(transaction)

        return transactions

    except csv.Error as exc:
        raise CsvFormatError(f"CSV oxunarkən xəta baş verdi: {exc}") from exc
