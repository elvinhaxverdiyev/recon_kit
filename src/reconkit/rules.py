
from abc import ABC, abstractmethod
from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal

from .models import Transaction


def _normalized_ratio(value: Decimal | int, maximum: Decimal | int) -> float:
    """Dəyərin maksimum limitə nisbətini 0.0–1.0 aralığında qaytarır."""
    if maximum == 0:
        return 0.0

    return float(value / maximum)


@dataclass(frozen=True, slots=True)
class Match:
    left: Transaction
    right: Transaction
    rule: str
    confidence: float
    reason: str


class Rule(ABC):
    """Bütün matching qaydalarının əsas interfeysi."""

    name: str

    @abstractmethod
    def find_match(
        self, left: Transaction, candidates: Sequence[Transaction]
    ) -> Match | None:
        """left üçün candidates arasından uyğun olanı tapır, yoxdursa None."""


class ExactReference(Rule):
    name = "exact_reference"

    def find_match(
        self, left: Transaction, candidates: Sequence[Transaction]
    ) -> Match | None:
        if not left.reference:
            return None

        eligible = [
            right
            for right in candidates
            if (
                right.reference == left.reference
                and right.amount == left.amount
                and right.currency == left.currency
                and right.direction == left.direction
            )
        ]

        if not eligible or len(eligible) > 1:
            return None

        right = eligible[0]

        return Match(
            left=left,
            right=right,
            rule=self.name,
            confidence=1.0,
            reason=(
                f"reference '{left.reference}', məbləğ, valyuta "
                f"və istiqamət eynidir"
            ),
        )


class AmountAndDate(Rule):
    name = "amount_and_date"

    def __init__(self, day_window: int = 2) -> None:
        if day_window < 0:
            raise ValueError("day_window mənfi ola bilməz")

        self.day_window = day_window

    def find_match(
        self, left: Transaction, candidates: Sequence[Transaction]
    ) -> Match | None:
        eligible: list[tuple[int, Transaction]] = []

        for right in candidates:
            if (
                right.amount != left.amount
                or right.currency != left.currency
                or right.direction != left.direction
            ):
                continue

            gap = abs((right.date - left.date).days)

            if gap <= self.day_window:
                eligible.append((gap, right))

        if not eligible:
            return None

        eligible.sort(key=lambda pair: pair[0])
        best_gap, best = eligible[0]

        # Eyni dərəcədə yaxın namizədlər varsa, seçim etmirik.
        if len(eligible) > 1 and eligible[1][0] == best_gap:
            return None

        date_ratio = _normalized_ratio(best_gap, self.day_window)
        confidence = max(0.5, 0.9 - 0.4 * date_ratio)

        return Match(
            left=left,
            right=best,
            rule=self.name,
            confidence=round(confidence, 4),
            reason=(
                f"məbləğ, valyuta və istiqamət eynidir, "
                f"tarix fərqi {best_gap} gün"
            ),
        )


class AmountTolerance(Rule):
    name = "amount_tolerance"

    def __init__(self, max_diff: Decimal | str, day_window: int = 2) -> None:
        if isinstance(max_diff, float):
            raise TypeError("max_diff float ola bilməz, Decimal və ya str verin")

        diff = Decimal(max_diff)

        if not diff.is_finite():
            raise ValueError("max_diff sonlu Decimal dəyəri olmalıdır")

        if diff < 0:
            raise ValueError("max_diff mənfi ola bilməz")

        if day_window < 0:
            raise ValueError("day_window mənfi ola bilməz")

        self.max_diff = diff
        self.day_window = day_window

    def find_match(
        self, left: Transaction, candidates: Sequence[Transaction]
    ) -> Match | None:
        eligible: list[tuple[Decimal, int, Transaction]] = []

        for right in candidates:
            if (
                right.currency != left.currency
                or right.direction != left.direction
            ):
                continue

            diff = abs(right.amount - left.amount)
            gap = abs((right.date - left.date).days)

            if diff <= self.max_diff and gap <= self.day_window:
                eligible.append((diff, gap, right))

        if not eligible:
            return None

        eligible.sort(key=lambda item: (item[0], item[1]))
        best_diff, best_gap, best = eligible[0]

        # Eyni dərəcədə uyğun namizədlər varsa, seçim etmirik.
        if len(eligible) > 1 and (
            eligible[1][0], eligible[1][1]
        ) == (best_diff, best_gap):
            return None

        amount_ratio = _normalized_ratio(best_diff, self.max_diff)
        date_ratio = _normalized_ratio(best_gap, self.day_window)

        confidence = max(
            0.3,
            0.7 - 0.2 * amount_ratio - 0.2 * date_ratio,
        )

        return Match(
            left=left,
            right=best,
            rule=self.name,
            confidence=round(confidence, 4),
            reason=(
                f"məbləğ fərqi {best_diff} {left.currency} "
                f"(limit {self.max_diff}), tarix fərqi {best_gap} gün"
            ),
        )
