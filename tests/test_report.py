import csv
import datetime
import json
from decimal import Decimal

from reconkit import (
    AmountTolerance,
    Direction,
    ExactReference,
    Reconciler,
    Transaction,
)

D = datetime.date(2026, 11, 3)


def tx(tx_id, amount, reference="", description=""):
    return Transaction(
        tx_id, D, Decimal(amount), "AZN", Direction.DEBIT, reference, description
    )


def run(description=""):
    ledger = [
        tx("L1", "100.00", "PAY-1"),
        tx("L2", "250.75", "PAY-2"),
        tx("L3", "80.00", "PAY-3", description),
    ]
    statement = [tx("S1", "100.00", "PAY-1"), tx("S2", "250.70", "PAY-2")]
    return Reconciler([ExactReference(), AmountTolerance("0.05")]).run(
        ledger, statement
    )


def read_csv(path):
    with path.open(newline="", encoding="utf-8-sig") as file:
        return list(csv.DictReader(file))


def test_json_keeps_amounts_as_strings(tmp_path):
    path = tmp_path / "result.json"
    run().to_json(path)

    data = json.loads(path.read_text(encoding="utf-8"))

    assert data["summary"] == {
        "matched": 2,
        "unmatched_left": 1,
        "unmatched_right": 0,
    }
    assert data["unmatched_left"][0]["amount"] == "80.00"


def test_breaks_csv_contains_only_unmatched(tmp_path):
    path = tmp_path / "breaks.csv"
    run().breaks_to_csv(path)

    rows = read_csv(path)

    assert [r["id"] for r in rows] == ["L3"]
    assert rows[0]["side"] == "ledger"


def test_csv_neutralizes_formulas(tmp_path):
    path = tmp_path / "breaks.csv"
    run(description='=HYPERLINK("http://evil.example")').breaks_to_csv(path)

    rows = read_csv(path)

    assert rows[0]["description"].startswith("'=")


def test_matches_csv_shows_difference(tmp_path):
    path = tmp_path / "matches.csv"
    run().matches_to_csv(path)

    rows = {r["left_id"]: r for r in read_csv(path)}

    assert rows["L1"]["difference"] == "0.00"
    assert rows["L2"]["difference"] == "-0.05"
    assert rows["L2"]["rule"] == "amount_tolerance"


def test_custom_delimiter(tmp_path):
    path = tmp_path / "breaks.csv"
    run().breaks_to_csv(path, delimiter=";")

    header = path.read_text(encoding="utf-8-sig").splitlines()[0]

    assert header.startswith("side;id;date")


def test_csv_neutralizes_formula_in_currency(tmp_path):
    path = tmp_path / "currency.csv"

    from reconkit.report import write_csv

    write_csv(
        path,
        ["currency"],
        [{"currency": "=1+1"}],
    )

    rows = read_csv(path)

    assert rows[0]["currency"] == "'=1+1"


def test_csv_neutralizes_formula_in_rule(tmp_path):
    path = tmp_path / "rule.csv"

    from reconkit.report import write_csv

    write_csv(
        path,
        ["rule"],
        [{"rule": "=HYPERLINK(\"http://evil.example\")"}],
    )

    rows = read_csv(path)

    assert rows[0]["rule"].startswith("'=")


def test_csv_neutralizes_formula_after_whitespace(tmp_path):
    from reconkit.report import write_csv

    dangerous_values = [
        "=1+1",
        " =1+1",
        "\t=1+1",
        "\n=1+1",
        "\r=1+1",
    ]

    path = tmp_path / "formula.csv"

    write_csv(
        path,
        ["description"],
        [{"description": value} for value in dangerous_values],
    )

    rows = read_csv(path)

    for row in rows:
        assert row["description"].startswith("'")
