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
    """Bütün matching qaydalarının əsas interfeysi.

    Yeni üslub: qayda yalnız ``score`` və ``make_match`` metodlarını
    yazır. ``Reconciler`` onlardan istifadə edərək qlobal ən yaxşı
    cütləşməni tapır və nəticə girişin sırasından asılı olmur.

    Köhnə üslub: yalnız ``find_match`` yazan xüsusi qaydalar da işləyir
    (``Reconciler`` onlar üçün əvvəlki ardıcıl davranışı saxlayır).
    """

    name: str

    def score(self, left: Transaction, right: Transaction) -> tuple | None:
        """Cütün uyğunluq açarı. Kiçik açar daha yaxşı uyğunluqdur.

        Cüt uyğun deyilsə None qaytarır.
        """
        raise NotImplementedError

    def make_match(
        self, left: Transaction, right: Transaction, key: tuple
    ) -> Match:
        raise NotImplementedError

    def find_match(
        self, left: Transaction, candidates: Sequence[Transaction]
    ) -> Match | None:
        """left üçün candidates arasından uyğun olanı tapır, yoxdursa None."""
        eligible: list[tuple[tuple, Transaction]] = []

        for right in candidates:
            key = self.score(left, right)
            if key is not None:
                eligible.append((key, right))

        if not eligible:
            return None

        eligible.sort(key=lambda item: item[0])
        best_key, best = eligible[0]

        # Eyni dərəcədə yaxın namizədlər varsa, seçim etmirik.
        if len(eligible) > 1 and eligible[1][0] == best_key:
            return None

        return self.make_match(left, best, best_key)


def normalize_reference(
    value: str, *, ignore_separators: bool = False
) -> str:
    """Referansı müqayisə üçün normallaşdırır.

    Kənar boşluqları silir, böyük/kiçik hərf fərqini aradan qaldırır
    və ardıcıl boşluqları birləşdirir. ``ignore_separators=True``
    olarsa, boşluq, tire, alt xətt, nöqtə və slash da atılır
    (``INV-001`` == ``INV 001`` == ``inv_001``).
    """
    text = " ".join(value.casefold().split())

    if ignore_separators:
        text = "".join(ch for ch in text if ch.isalnum())

    return text


class ExactReference(Rule):
    name = "exact_reference"

    def __init__(
        self,
        normalize: bool = True,
        ignore_separators: bool = False,
    ) -> None:
        self.normalize = normalize
        self.ignore_separators = ignore_separators

    def _key(self, reference: str) -> str:
        if not self.normalize:
            return reference

        return normalize_reference(
            reference, ignore_separators=self.ignore_separators
        )

    def score(self, left: Transaction, right: Transaction) -> tuple | None:
        left_key = self._key(left.reference)

        if not left_key:
            return None

        if (
            self._key(right.reference) == left_key
            and right.amount == left.amount
            and right.currency == left.currency
            and right.direction == left.direction
        ):
            return (0,)

        return None

    def make_match(
        self, left: Transaction, right: Transaction, key: tuple
    ) -> Match:
        if left.reference == right.reference:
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

        return Match(
            left=left,
            right=right,
            rule=self.name,
            confidence=0.95,
            reason=(
                f"reference normallaşdırmadan sonra eynidir "
                f"('{left.reference}' ~ '{right.reference}'), "
                f"məbləğ, valyuta və istiqamət eynidir"
            ),
        )


class AmountAndDate(Rule):
    name = "amount_and_date"

    def __init__(self, day_window: int = 2) -> None:
        if day_window < 0:
            raise ValueError("day_window mənfi ola bilməz")

        self.day_window = day_window

    def score(self, left: Transaction, right: Transaction) -> tuple | None:
        if (
            right.amount != left.amount
            or right.currency != left.currency
            or right.direction != left.direction
        ):
            return None

        gap = abs((right.date - left.date).days)

        if gap <= self.day_window:
            return (gap,)

        return None

    def make_match(
        self, left: Transaction, right: Transaction, key: tuple
    ) -> Match:
        (gap,) = key
        date_ratio = _normalized_ratio(gap, self.day_window)
        confidence = max(0.5, 0.9 - 0.4 * date_ratio)

        return Match(
            left=left,
            right=right,
            rule=self.name,
            confidence=round(confidence, 4),
            reason=(
                f"məbləğ, valyuta və istiqamət eynidir, "
                f"tarix fərqi {gap} gün"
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

    def score(self, left: Transaction, right: Transaction) -> tuple | None:
        if (
            right.currency != left.currency
            or right.direction != left.direction
        ):
            return None

        diff = abs(right.amount - left.amount)
        gap = abs((right.date - left.date).days)

        if diff <= self.max_diff and gap <= self.day_window:
            return (diff, gap)

        return None

    def make_match(
        self, left: Transaction, right: Transaction, key: tuple
    ) -> Match:
        diff, gap = key
        amount_ratio = _normalized_ratio(diff, self.max_diff)
        date_ratio = _normalized_ratio(gap, self.day_window)

        confidence = max(
            0.3,
            0.7 - 0.2 * amount_ratio - 0.2 * date_ratio,
        )

        return Match(
            left=left,
            right=right,
            rule=self.name,
            confidence=round(confidence, 4),
            reason=(
                f"məbləğ fərqi {diff} {left.currency} "
                f"(limit {self.max_diff}), tarix fərqi {gap} gün"
            ),
        )