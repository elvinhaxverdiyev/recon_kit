import datetime
from decimal import Decimal

import pytest

from reconkit import CsvFormatError, Direction, ExactReference, Reconciler, load_csv


def write(tmp_path, text, name="data.csv"):
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return path


def test_signed_amount_sets_direction(tmp_path):
    path = write(
        tmp_path,
        "id,date,amount,currency,reference\n"
        "1,2026-11-03,-100.50,azn,PAY-1\n"
        "2,2026-11-04,20.00,AZN,PAY-2\n",
    )

    txs = load_csv(path)

    assert txs[0].direction == Direction.DEBIT
    assert txs[0].amount == Decimal("100.50")
    assert txs[0].currency == "AZN"
    assert txs[1].direction == Direction.CREDIT


def test_custom_columns_and_formats(tmp_path):
    path = write(
        tmp_path,
        "No;Tarix;Mebleg;Valyuta;Tip;Aciqlama\n"
        "A1;03.11.2026;1.234,56;AZN;debit;Kommunal\n",
    )

    txs = load_csv(
        path,
        columns={
            "id": "No",
            "date": "Tarix",
            "amount": "Mebleg",
            "currency": "Valyuta",
            "direction": "Tip",
            "description": "Aciqlama",
        },
        delimiter=";",
        date_format="%d.%m.%Y",
        decimal_separator=",",
        thousands_separator=".",
    )

    assert txs[0].amount == Decimal("1234.56")
    assert txs[0].date == datetime.date(2026, 11, 3)
    assert txs[0].direction == Direction.DEBIT
    assert txs[0].description == "Kommunal"


@pytest.mark.parametrize("bad", ["NaN", "Infinity", "abc", ""])
def test_non_finite_or_invalid_amount_is_rejected(tmp_path, bad):
    path = write(tmp_path, f"id,date,amount,currency\n1,2026-11-03,{bad},AZN\n")

    with pytest.raises(CsvFormatError, match="sətir 2"):
        load_csv(path)


def test_missing_required_column(tmp_path):
    path = write(tmp_path, "id,date\n1,2026-11-03\n")

    with pytest.raises(CsvFormatError, match="amount"):
        load_csv(path)


def test_error_reports_line_number(tmp_path):
    path = write(
        tmp_path,
        "id,date,amount,currency\n"
        "1,2026-11-03,-5.00,AZN\n"
        "2,03/11/2026,-5.00,AZN\n",
    )

    with pytest.raises(CsvFormatError, match="sətir 3"):
        load_csv(path)


def test_default_currency(tmp_path):
    path = write(tmp_path, "date,amount\n2026-11-03,-5.00\n")

    assert load_csv(path, default_currency="azn")[0].currency == "AZN"
    with pytest.raises(CsvFormatError):
        load_csv(path)


def test_duplicate_id_is_rejected(tmp_path):
    path = write(
        tmp_path,
        "id,date,amount,currency\n"
        "1,2026-11-03,-5.00,AZN\n"
        "1,2026-11-04,-6.00,AZN\n",
    )

    with pytest.raises(CsvFormatError, match="təkrarlanan"):
        load_csv(path)


def test_blank_rows_are_skipped(tmp_path):
    path = write(
        tmp_path,
        "id,date,amount,currency\n"
        "1,2026-11-03,-5.00,AZN\n"
        "\n"
        ",,,\n"
        "2,2026-11-04,5.00,AZN\n",
    )

    assert len(load_csv(path)) == 2


def test_ids_are_generated_when_column_is_missing(tmp_path):
    path = write(
        tmp_path,
        "date,amount,currency\n2026-11-03,-5.00,AZN\n2026-11-04,-6.00,AZN\n",
    )

    txs = load_csv(path, id_prefix="S-")

    assert [t.id for t in txs] == ["S-2", "S-3"]


def test_end_to_end_with_reconciler(tmp_path):
    ledger_file = write(
        tmp_path,
        "id,date,amount,currency,reference\n"
        "L1,2026-11-03,-100.00,AZN,PAY-1\n"
        "L2,2026-11-03,-9.00,AZN,PAY-2\n",
        "ledger.csv",
    )
    statement_file = write(
        tmp_path,
        "date,amount,currency,reference\n2026-11-03,-100.00,AZN,PAY-1\n",
        "statement.csv",
    )

    result = Reconciler([ExactReference()]).run(
        load_csv(ledger_file, id_prefix="L-"),
        load_csv(statement_file, id_prefix="S-"),
    )

    assert result.summary == {
        "matched": 1,
        "unmatched_left": 1,
        "unmatched_right": 0,
    }
    assert result.unmatched_left[0].id == "L2"


def test_duplicate_headers_are_rejected(tmp_path):
    path = write(
        tmp_path,
        "id,date,amount,currency, date \n"
        "1,2026-11-03,-5.00,AZN,extra\n",
    )

    with pytest.raises(CsvFormatError, match="təkrarlanan"):
        load_csv(path)


def test_empty_header_is_rejected(tmp_path):
    path = write(
        tmp_path,
        "id,date,amount,currency,\n"
        "1,2026-11-03,-5.00,AZN,extra\n",
    )

    with pytest.raises(CsvFormatError, match="boş sütun"):
        load_csv(path)


def test_extra_columns_are_rejected(tmp_path):
    path = write(
        tmp_path,
        "id,date,amount,currency\n"
        "1,2026-11-03,-5.00,AZN,extra\n",
    )

    with pytest.raises(CsvFormatError, match="artıq sütun"):
        load_csv(path)


def test_missing_columns_in_row_are_rejected(tmp_path):
    path = write(
        tmp_path,
        "id,date,amount,currency\n"
        "1,2026-11-03,-5.00\n",
    )

    with pytest.raises(CsvFormatError, match="əskik sütun"):
        load_csv(path)


def test_file_size_limit_is_enforced(tmp_path):
    path = write(
        tmp_path,
        "date,amount,currency\n2026-11-03,-5.00,AZN\n",
    )

    with pytest.raises(CsvFormatError, match="maksimum ölçü"):
        load_csv(path, max_file_size=10)


def test_row_limit_is_enforced(tmp_path):
    path = write(
        tmp_path,
        "date,amount,currency\n"
        "2026-11-03,-5.00,AZN\n"
        "2026-11-04,-6.00,AZN\n",
    )

    with pytest.raises(CsvFormatError, match="maksimum sətir"):
        load_csv(path, max_rows=1)


def test_limits_can_be_disabled(tmp_path):
    path = write(
        tmp_path,
        "date,amount,currency\n2026-11-03,-5.00,AZN\n",
    )

    result = load_csv(
        path,
        max_file_size=None,
        max_rows=None,
    )

    assert len(result) == 1


@pytest.mark.parametrize("bad", [0, -1, 1.5, True])
def test_invalid_limits_are_rejected(tmp_path, bad):
    path = write(
        tmp_path,
        "date,amount,currency\n2026-11-03,-5.00,AZN\n",
    )

    with pytest.raises(ValueError):
        load_csv(path, max_rows=bad)
