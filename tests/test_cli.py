from reconkit.cli import main

LEDGER = (
    "id,date,amount,currency,reference\n"
    "L1,2026-11-03,-100.00,AZN,PAY-1\n"
    "L2,2026-11-03,-250.75,AZN,PAY-2\n"
)
STATEMENT = (
    "date,amount,currency,reference\n"
    "2026-11-03,-100.00,AZN,PAY-1\n"
    "2026-11-04,-250.70,AZN,PAY-2\n"
)


def files(tmp_path, ledger=LEDGER, statement=STATEMENT):
    (tmp_path / "ledger.csv").write_text(ledger, encoding="utf-8")
    (tmp_path / "statement.csv").write_text(statement, encoding="utf-8")
    return str(tmp_path / "ledger.csv"), str(tmp_path / "statement.csv")


def test_all_matched_with_tolerance_returns_zero(tmp_path, capsys):
    ledger, statement = files(tmp_path)
    out = tmp_path / "out"

    code = main(["run", ledger, statement, "--tolerance", "0.05", "--out", str(out)])

    assert code == 0
    assert "Uyğunlaşdı:        2" in capsys.readouterr().out
    assert (out / "result.json").exists()
    assert (out / "matches.csv").exists()
    assert (out / "breaks.csv").exists()


def test_breaks_return_one(tmp_path):
    ledger, statement = files(tmp_path)

    code = main(["run", ledger, statement, "--out", str(tmp_path / "out")])

    assert code == 1  # tolerantlıq yoxdur, PAY-2 uyğunlaşmır


def test_missing_file_returns_two(tmp_path, capsys):
    code = main(["run", str(tmp_path / "yox.csv"), str(tmp_path / "yox2.csv")])

    assert code == 2
    assert "Xəta" in capsys.readouterr().err


def test_bad_csv_returns_two(tmp_path, capsys):
    ledger, statement = files(tmp_path, ledger="id,date\nL1,2026-11-03\n")

    code = main(["run", ledger, statement])

    assert code == 2
    assert "amount" in capsys.readouterr().err


def test_invert_statement_flag(tmp_path):
    mirrored = (
        "date,amount,currency,reference\n"
        "2026-11-03,100.00,AZN,PAY-1\n"  # bankın gözü ilə: kredit
    )
    ledger, statement = files(
        tmp_path,
        ledger="id,date,amount,currency,reference\nL1,2026-11-03,-100.00,AZN,PAY-1\n",
        statement=mirrored,
    )

    without = main(["run", ledger, statement, "--out", str(tmp_path / "a")])
    with_flag = main(
        ["run", ledger, statement, "--invert-statement", "--out", str(tmp_path / "b")]
    )

    assert without == 1
    assert with_flag == 0


import pytest

from reconkit.cli import build_parser


@pytest.mark.parametrize(
    "days",
    ["-1", "-10", "-100"],
)
def test_cli_rejects_negative_days(days):
    parser = build_parser()

    with pytest.raises(SystemExit) as exc:
        parser.parse_args([
            "run",
            "ledger.csv",
            "statement.csv",
            "--days",
            days,
        ])

    assert exc.value.code == 2


@pytest.mark.parametrize(
    "days",
    ["abc", "1.5"],
)
def test_cli_rejects_invalid_days(days):
    parser = build_parser()

    with pytest.raises(SystemExit) as exc:
        parser.parse_args([
            "run",
            "ledger.csv",
            "statement.csv",
            "--days",
            days,
        ])

    assert exc.value.code == 2


def test_cli_accepts_zero_days():
    args = build_parser().parse_args([
        "run",
        "ledger.csv",
        "statement.csv",
        "--days",
        "0",
    ])

    assert args.days == 0
