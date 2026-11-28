
import datetime
from dataclasses import dataclass
from decimal import Decimal
from enum import Enum


class Direction(str, Enum):
    DEBIT = "debit"
    CREDIT = "credit"


@dataclass(frozen=True, slots=True)
class Transaction:
    id: str
    date: datetime.date
    amount: Decimal
    currency: str
    direction: Direction
    reference: str = ""
    description: str = ""

    def __post_init__(self) -> None:
        if not isinstance(self.amount, Decimal):
            raise TypeError(
                "amount Decimal olmalıdır, float və ya str yox"
            )

        if not self.amount.is_finite():
            raise ValueError(
                "amount sonlu Decimal dəyəri olmalıdır"
            )

        if self.amount <= 0:
            raise ValueError("amount müsbət olmalıdır")

        # frozen olduğu üçün birbaşa mənimsətmək olmur
        object.__setattr__(self, "currency", self.currency.upper())
