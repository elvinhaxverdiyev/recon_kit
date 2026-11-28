import dataclasses
from collections.abc import Iterable

from .models import Direction, Transaction

_FLIPPED = {
    Direction.DEBIT: Direction.CREDIT,
    Direction.CREDIT: Direction.DEBIT,
}


def invert_directions(transactions: Iterable[Transaction]) -> list[Transaction]:
    """Hər əməliyyatın istiqamətini əksinə çevirir (yeni siyahı qaytarır).

    Nostro/vostro hesablarında bank çıxarışı ledger-in güzgü əksidir:
    bizim debet bankın kreditidir. Uyğunlaşdırmadan əvvəl çıxarışı çevirin.
    """
    return [
        dataclasses.replace(tx, direction=_FLIPPED[tx.direction])
        for tx in transactions
    ]