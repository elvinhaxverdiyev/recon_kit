import argparse
import sys
from collections.abc import Sequence
from decimal import Decimal, InvalidOperation
from pathlib import Path

from .loaders import CsvFormatError, load_csv
from .reconciler import Reconciler
from .rules import AmountAndDate, AmountTolerance, ExactReference
from .transforms import invert_directions


def _decimal(text: str) -> Decimal:
    try:
        value = Decimal(text)
    except InvalidOperation:
        raise argparse.ArgumentTypeError(
            f"ədəd deyil: {text!r}"
        ) from None

    if not value.is_finite() or value < 0:
        raise argparse.ArgumentTypeError(
            "mənfi olmayan sonlu ədəd olmalıdır"
        )

    return value


def _non_negative_days(text: str) -> int:
    try:
        value = int(text)
    except ValueError:
        raise argparse.ArgumentTypeError(
            f"tam ədəd olmalıdır: {text!r}"
        ) from None

    if value < 0:
        raise argparse.ArgumentTypeError(
            "gün sayı mənfi ola bilməz"
        )

    return value


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="reconkit",
        description="Ledger və bank çıxarışının uyğunlaşdırılması",
    )

    sub = parser.add_subparsers(
        dest="command",
        required=True,
    )

    run = sub.add_parser(
        "run",
        help="iki CSV faylını uyğunlaşdır",
    )

    run.add_argument(
        "ledger",
        type=Path,
        help="ledger CSV faylı",
    )

    run.add_argument(
        "statement",
        type=Path,
        help="bank çıxarışı CSV faylı",
    )

    run.add_argument(
        "--tolerance",
        type=_decimal,
        default=Decimal(0),
        help="məbləğ tolerantlığı, məsələn 0.05 (default: yoxdur)",
    )

    run.add_argument(
        "--days",
        type=_non_negative_days,
        default=2,
        help="tarix pəncərəsi, gün (default: 2)",
    )

    run.add_argument(
        "--invert-statement",
        action="store_true",
        help="çıxarışın istiqamətini çevir (nostro/vostro üçün)",
    )

    run.add_argument(
        "--no-normalize-reference",
        dest="normalize_reference",
        action="store_false",
        help=(
            "reference-ləri sərt müqayisə et "
            "(default: böyük/kiçik hərf və boşluq fərqi nəzərə alınmır)"
        ),
    )

    run.add_argument(
        "--ignore-separators",
        action="store_true",
        help=(
            "reference-də tire, boşluq, alt xətt, nöqtə və slash-ı "
            "nəzərə alma (INV-001 = INV 001 = inv_001)"
        ),
    )

    run.add_argument(
        "--delimiter",
        default=",",
        help="CSV ayırıcısı (default: ,)",
    )

    run.add_argument(
        "--decimal-separator",
        default=".",
        help="onluq işarə (default: .)",
    )

    run.add_argument(
        "--date-format",
        default="%Y-%m-%d",
        help="tarix formatı (default: %%Y-%%m-%%d)",
    )

    run.add_argument(
        "--currency",
        default=None,
        help="CSV-də valyuta sütunu yoxdursa, istifadə olunacaq valyuta",
    )

    run.add_argument(
        "--out",
        type=Path,
        default=Path("."),
        help="hesabatların yazılacağı qovluq (default: cari)",
    )

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.ignore_separators and not args.normalize_reference:
        parser.error(
            "--ignore-separators və --no-normalize-reference "
            "birlikdə işlədilə bilməz"
        )

    options = {
        "delimiter": args.delimiter,
        "decimal_separator": args.decimal_separator,
        "date_format": args.date_format,
        "default_currency": args.currency,
    }

    try:
        ledger = load_csv(
            args.ledger,
            id_prefix="L-",
            **options,
        )

        statement = load_csv(
            args.statement,
            id_prefix="S-",
            **options,
        )

    except (CsvFormatError, OSError) as exc:
        print(f"Xəta: {exc}", file=sys.stderr)
        return 2

    if args.invert_statement:
        statement = invert_directions(statement)

    rules = [
        ExactReference(
            normalize=args.normalize_reference,
            ignore_separators=args.ignore_separators,
        ),
        AmountAndDate(day_window=args.days),
    ]

    if args.tolerance > 0:
        rules.append(
            AmountTolerance(
                args.tolerance,
                day_window=args.days,
            )
        )

    result = Reconciler(rules).run(
        ledger,
        statement,
    )

    args.out.mkdir(
        parents=True,
        exist_ok=True,
    )

    result.to_json(args.out / "result.json")

    result.matches_to_csv(
        args.out / "matches.csv",
        delimiter=args.delimiter,
    )

    result.breaks_to_csv(
        args.out / "breaks.csv",
        delimiter=args.delimiter,
    )

    summary = result.summary

    print(f"Uyğunlaşdı:        {summary['matched']}")
    print(f"Ledger-də qalan:   {summary['unmatched_left']}")
    print(f"Çıxarışda qalan:   {summary['unmatched_right']}")
    print(f"Hesabatlar: {args.out}")

    has_breaks = (
        summary["unmatched_left"]
        or summary["unmatched_right"]
    )

    return 1 if has_breaks else 0


if __name__ == "__main__":
    sys.exit(main())