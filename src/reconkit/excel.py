import datetime
import zipfile
from collections.abc import Mapping
from decimal import Decimal
from pathlib import Path

from .loaders import (
    _DEFAULT_MAX_FILE_SIZE,
    _DEFAULT_MAX_ROWS,
    _OPTIONAL,
    _REQUIRED,
    CsvFormatError,
    _parse_amount,
    _parse_direction,
    _validate_limit,
)
from .models import Direction, Transaction


class ExcelFormatError(CsvFormatError):
    """Excel faylında format və ya məlumat xətası.

    CsvFormatError-un alt sinfidir ki, CLI-dəki mövcud except bloku
    bu xətanı da tutsun.
    """


_SUPPORTED_SUFFIXES = {".xlsx", ".xlsm"}


def _text(value: object) -> str:
    """Xananı mətnə çevirir (id, valyuta, reference, description üçün)."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return str(value)
    if isinstance(value, float) and value.is_integer():
        return str(int(value))  # 1001.0 -> "1001"
    if isinstance(value, (datetime.datetime, datetime.date)):
        return value.isoformat()
    return str(value).strip()


def _to_amount(
    value: object, decimal_separator: str, thousands_separator: str | None
) -> Decimal:
    if isinstance(value, bool):
        raise ValueError(f"məbləğ oxunmadı: {value!r}")

    if isinstance(value, Decimal):
        result = value
    elif isinstance(value, int):
        result = Decimal(value)
    elif isinstance(value, float):
        # float-u birbaşa yox, mətn üzərindən çeviririk: 0.1 -> Decimal("0.1")
        result = Decimal(repr(value))
    elif isinstance(value, str):
        return _parse_amount(value, decimal_separator, thousands_separator)
    else:
        raise ValueError(f"məbləğ oxunmadı: {value!r}")

    if not result.is_finite():
        raise ValueError(f"məbləğ sonlu ədəd olmalıdır: {value!r}")
    return result


def _to_date(value: object, date_format: str) -> datetime.date:
    if isinstance(value, datetime.datetime):
        return value.date()
    if isinstance(value, datetime.date):
        return value
    if isinstance(value, str):
        return datetime.datetime.strptime(value.strip(), date_format).date()
    raise ValueError(f"tarix oxunmadı: {value!r}")


def load_excel(
    path: str | Path,
    *,
    sheet: str | None = None,
    columns: Mapping[str, str] | None = None,
    date_format: str = "%Y-%m-%d",
    decimal_separator: str = ".",
    thousands_separator: str | None = None,
    default_currency: str | None = None,
    id_prefix: str = "row-",
    max_file_size: int | None = _DEFAULT_MAX_FILE_SIZE,
    max_rows: int | None = _DEFAULT_MAX_ROWS,
) -> list[Transaction]:
    """Excel (.xlsx / .xlsm) faylını Transaction siyahısına çevirir.

    sheet:
        Vərəqin adı. None verilərsə, ilk vərəq oxunur.

    Qalan parametrlər load_csv ilə eynidir. İlk sətir başlıq sayılır.
    Düsturlu xanalar üçün Excel-in son saxladığı hesablanmış dəyər
    oxunur (fayl Excel-də açılıb saxlanmayıbsa, dəyər boş ola bilər).
    """
    _validate_limit("max_file_size", max_file_size)
    _validate_limit("max_rows", max_rows)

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

        if any(
            not isinstance(value, str) or not value.strip()
            for value in columns.values()
        ):
            raise ValueError("sütun adları boş olmayan mətn olmalıdır")

        mapping.update({key: value.strip() for key, value in columns.items()})

    try:
        from openpyxl import load_workbook
        from openpyxl.utils.exceptions import InvalidFileException
    except ImportError:
        raise ImportError(
            "Excel dəstəyi üçün openpyxl lazımdır: "
            "pip install ledger-recon-kit[excel]"
        ) from None

    file_path = Path(path)
    suffix = file_path.suffix.lower()

    if suffix == ".xls":
        raise ExcelFormatError(
            "köhnə .xls formatı dəstəklənmir; faylı Excel-də "
            ".xlsx kimi saxlayın"
        )

    if suffix not in _SUPPORTED_SUFFIXES:
        raise ExcelFormatError(
            f"dəstəklənməyən fayl növü: {file_path.suffix!r} "
            f"(gözlənilən: .xlsx, .xlsm)"
        )

    if max_file_size is not None:
        file_size = file_path.stat().st_size

        if file_size > max_file_size:
            raise ExcelFormatError(
                f"Excel faylı maksimum ölçünü keçir: "
                f"{file_size} byte (limit: {max_file_size} byte)"
            )

    try:
        workbook = load_workbook(
            file_path, read_only=True, data_only=True
        )
    except (InvalidFileException, zipfile.BadZipFile, KeyError) as exc:
        raise ExcelFormatError(
            f"Excel faylı oxuna bilmədi (zədəli və ya şifrəli ola bilər): {exc}"
        ) from exc

    try:
        if sheet is None:
            worksheet = workbook.worksheets[0]
        elif sheet in workbook.sheetnames:
            worksheet = workbook[sheet]
        else:
            raise ExcelFormatError(
                f"vərəq tapılmadı: {sheet!r} "
                f"(mövcud vərəqlər: {workbook.sheetnames})"
            )

        rows = worksheet.iter_rows(values_only=True)

        header_row = next(rows, None)

        if header_row is None:
            raise ExcelFormatError("Excel vərəqi boşdur və ya başlıq yoxdur")

        raw_headers = list(header_row)

        # Sondakı boş xanalar başlıq sayılmır.
        while raw_headers and raw_headers[-1] is None:
            raw_headers.pop()

        if not raw_headers:
            raise ExcelFormatError("Excel vərəqi boşdur və ya başlıq yoxdur")

        headers = [_text(header) for header in raw_headers]

        if any(not header for header in headers):
            raise ExcelFormatError("Excel-də boş sütun adı var")

        normalized_headers = [header.casefold() for header in headers]

        if len(normalized_headers) != len(set(normalized_headers)):
            raise ExcelFormatError("Excel-də təkrarlanan sütun adları var")

        missing = [
            mapping[field]
            for field in _REQUIRED
            if mapping[field] not in headers
        ]

        if missing:
            raise ExcelFormatError(
                f"Excel-də tələb olunan sütun tapılmadı: {missing}"
            )

        index = {header: position for position, header in enumerate(headers)}

        has_id = mapping["id"] in index
        has_currency = mapping["currency"] in index
        has_direction = mapping["direction"] in index

        if not has_currency and not default_currency:
            raise ExcelFormatError(
                "valyuta sütunu yoxdur, default_currency verilməlidir"
            )

        def cell(row: tuple, field: str) -> object:
            position = index.get(mapping[field])
            if position is None or position >= len(row):
                return None
            return row[position]

        transactions: list[Transaction] = []
        seen_ids: set[str] = set()

        # Başlıq 1-ci sətirdir, məlumat 2-ci sətirdən başlayır.
        for row_count, row in enumerate(rows, start=1):
            line_no = row_count + 1

            if max_rows is not None and row_count > max_rows:
                raise ExcelFormatError(
                    f"Excel maksimum sətir sayını keçir: {max_rows}"
                )

            # Tamamilə boş sətirləri ötür.
            if all(
                value is None
                or (isinstance(value, str) and not value.strip())
                for value in row
            ):
                continue

            # Başlıqlardan kənarda dolu xana varsa, bu format xətasıdır.
            extra = row[len(headers):]
            if any(
                value is not None
                and not (isinstance(value, str) and not value.strip())
                for value in extra
            ):
                raise ExcelFormatError(
                    f"sətir {line_no}: gözləniləndən artıq sütun var"
                )

            try:
                amount = _to_amount(
                    cell(row, "amount"),
                    decimal_separator,
                    thousands_separator,
                )

                if has_direction:
                    direction = _parse_direction(_text(cell(row, "direction")))
                else:
                    direction = (
                        Direction.DEBIT if amount < 0 else Direction.CREDIT
                    )
                    amount = abs(amount)

                currency = (
                    _text(cell(row, "currency"))
                    if has_currency
                    else (default_currency or "")
                )

                if not currency:
                    raise ValueError("valyuta boşdur")

                tx_id = (
                    _text(cell(row, "id")) if has_id else ""
                ) or f"{id_prefix}{line_no}"

                if tx_id in seen_ids:
                    raise ValueError(f"təkrarlanan id: {tx_id!r}")

                tx_date = _to_date(cell(row, "date"), date_format)

                transaction = Transaction(
                    id=tx_id,
                    date=tx_date,
                    amount=amount,
                    currency=currency,
                    direction=direction,
                    reference=_text(cell(row, "reference")),
                    description=_text(cell(row, "description")),
                )

            except ValueError as exc:
                raise ExcelFormatError(f"sətir {line_no}: {exc}") from exc

            seen_ids.add(tx_id)
            transactions.append(transaction)

        return transactions

    finally:
        workbook.close()