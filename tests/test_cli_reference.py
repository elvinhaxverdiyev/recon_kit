import pytest

from reconkit.cli import build_parser, main

LEDGER = (
    "id,date,amount,currency,reference\n"
    "L1,2026-11-03,-100.00,AZN,inv-001\n"
)


def statement(reference, date="2026-11-10"):
    # Tarix pəncərədən kənardadır: yalnız reference qaydası uyğunlaşdıra bilər.
    return (
        "date,amount,currency,reference\n"
        f"{date},-100.00,AZN,{reference}\n"
    )


def run(tmp_path, ref, *flags):
    (tmp_path / "ledger.csv").write_text(LEDGER, encoding="utf-8")
    (tmp_path / "statement.csv").write_text(statement(ref), encoding="utf-8")

    return main(
        [
            "run",
            str(tmp_path / "ledger.csv"),
            str(tmp_path / "statement.csv"),
            *flags,
            "--out",
            str(tmp_path / "out"),
        ]
    )


def test_defaults_normalize_case(tmp_path):
    assert run(tmp_path, "INV-001") == 0


def test_no_normalize_reference_is_strict(tmp_path):
    assert run(tmp_path, "INV-001", "--no-normalize-reference") == 1


def test_separators_differ_by_default(tmp_path):
    assert run(tmp_path, "INV 001") == 1


def test_ignore_separators_matches(tmp_path):
    assert run(tmp_path, "INV 001", "--ignore-separators") == 0


def test_flags_cannot_be_combined(tmp_path, capsys):
    with pytest.raises(SystemExit) as exc:
        run(
            tmp_path,
            "INV-001",
            "--ignore-separators",
            "--no-normalize-reference",
        )

    assert exc.value.code == 2
    assert "birlikdə" in capsys.readouterr().err


def test_parser_defaults():
    args = build_parser().parse_args(["run", "a.csv", "b.csv"])

    assert args.normalize_reference is True
    assert args.ignore_separators is False