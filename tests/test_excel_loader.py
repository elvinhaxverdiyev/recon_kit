import datetime
from decimal import Decimal

import pytest

openpyxl = pytest.importorskip("openpyxl")

from reconkit import CsvFormatError, Direction, load_excel  # noqa: E402
from reconkit.excel import ExcelFormatError  # noqa: E402


def make_xlsx(tmp_path, rows, name="data.xlsx", sheet_title=None):
    wb = openpyxl.Workbook()
    ws = wb.active
    if sheet_title:
        ws.title = sheet_title
    for row in rows:
        ws.append(row)
    path = tmp_path / name
    wb.save(path)
    return path


HEADER = ["id", "date", "amount", "currency", "direction", "reference"]


def test_native_excel_types(tmp_path):
    path = make_xlsx(
        tmp_path,
        [
            HEADER,
            [1001, datetime.datetime(2026, 12, 1), 100.5, "azn", "debit", 555],
            ["B2", datetime.date(2026, 12, 2), Decimal("20.10"), "AZN", "cr", "x"],
        ],
    )

    txs = load_excel(path)

    assert txs[0].id == "1001"
    assert txs[0].date == datetime.date(2026, 12, 1)
    assert txs[0].amount == Decimal("100.5")
    assert txs[0].currency == "AZN"
    assert txs[0].direction == Direction.DEBIT
    assert txs[0].reference == "555"
    assert txs[1].direction == Direction.CREDIT


def test_float_is_not_binary_noise(tmp_path):
    path = make_xlsx(tmp_path, [HEADER, ["1", "2026-12-01", 0.1, "AZN", "debit", ""]])
    assert load_excel(path)[0].amount == Decimal("0.1")


def test_text_cells_with_formats_and_signed_amount(tmp_path):
    path = make_xlsx(
        tmp_path,
        [
            ["No", "Tarix", "Mebleg", "Aciqlama"],
            ["A1", "03.12.2026", "-1.234,56", "Kommunal"],
        ],
    )

    txs = load_excel(
        path,
        columns={
            "id": "No",
            "date": "Tarix",
            "amount": "Mebleg",
            "description": "Aciqlama",
        },
        date_format="%d.%m.%Y",
        decimal_separator=",",
        thousands_separator=".",
        default_currency="AZN",
    )

    assert txs[0].amount == Decimal("1234.56")
    assert txs[0].direction == Direction.DEBIT
    assert txs[0].description == "Kommunal"


def test_sheet_selection_and_missing_sheet(tmp_path):
    path = make_xlsx(
        tmp_path,
        [HEADER, ["1", "2026-12-01", 5, "AZN", "debit", ""]],
        sheet_title="Ledger",
    )

    assert len(load_excel(path, sheet="Ledger")) == 1

    with pytest.raises(ExcelFormatError, match="vərəq tapılmadı"):
        load_excel(path, sheet="Yoxdur")


def test_blank_rows_skipped_and_line_numbers_are_excel_rows(tmp_path):
    path = make_xlsx(
        tmp_path,
        [
            HEADER,
            [None] * 6,
            ["1", "2026-12-01", 5, "AZN", "debit", ""],
            ["2", "2026-12-01", "abc", "AZN", "debit", ""],
        ],
    )

    with pytest.raises(ExcelFormatError, match="sətir 4"):
        load_excel(path)


def test_missing_required_column(tmp_path):
    path = make_xlsx(tmp_path, [["id", "date"], ["1", "2026-12-01"]])
    with pytest.raises(ExcelFormatError, match="tələb olunan sütun"):
        load_excel(path, default_currency="AZN")


def test_currency_required(tmp_path):
    path = make_xlsx(tmp_path, [["date", "amount"], ["2026-12-01", 5]])
    with pytest.raises(ExcelFormatError, match="default_currency"):
        load_excel(path)


def test_duplicate_id_and_duplicate_header(tmp_path):
    dup_id = make_xlsx(
        tmp_path,
        [HEADER, ["1", "2026-12-01", 5, "AZN", "debit", ""],
         ["1", "2026-12-01", 5, "AZN", "debit", ""]],
        name="a.xlsx",
    )
    with pytest.raises(ExcelFormatError, match="təkrarlanan id"):
        load_excel(dup_id)

    dup_header = make_xlsx(tmp_path, [["date", "Date", "amount"]], name="b.xlsx")
    with pytest.raises(ExcelFormatError, match="təkrarlanan"):
        load_excel(dup_header, default_currency="AZN")


def test_extra_column_in_data_row(tmp_path):
    path = make_xlsx(
        tmp_path,
        [["date", "amount"], ["2026-12-01", 5, "artıq"]],
    )
    with pytest.raises(ExcelFormatError, match="artıq sütun"):
        load_excel(path, default_currency="AZN")


def test_limits(tmp_path):
    path = make_xlsx(
        tmp_path,
        [HEADER]
        + [[str(i), "2026-12-01", 5, "AZN", "debit", ""] for i in range(3)],
    )

    with pytest.raises(ExcelFormatError, match="sətir sayını"):
        load_excel(path, max_rows=2)

    with pytest.raises(ExcelFormatError, match="ölçünü"):
        load_excel(path, max_file_size=10)

    with pytest.raises(ValueError):
        load_excel(path, max_rows=0)


def test_legacy_xls_and_wrong_type_and_corrupt(tmp_path):
    with pytest.raises(ExcelFormatError, match=r"\.xls"):
        load_excel(tmp_path / "old.xls")

    csv_path = tmp_path / "data.csv"
    csv_path.write_text("a,b", encoding="utf-8")
    with pytest.raises(ExcelFormatError, match="dəstəklənməyən"):
        load_excel(csv_path)

    fake = tmp_path / "fake.xlsx"
    fake.write_bytes(b"bu excel deyil")
    with pytest.raises(ExcelFormatError):
        load_excel(fake)


def test_excel_error_is_csv_format_error(tmp_path):
    assert issubclass(ExcelFormatError, CsvFormatError)


def test_empty_workbook(tmp_path):
    path = make_xlsx(tmp_path, [])
    with pytest.raises(ExcelFormatError, match="boşdur"):
        load_excel(path)