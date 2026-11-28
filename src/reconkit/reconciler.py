import json
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path

from .models import Transaction
from .report import (
    BREAK_FIELDS,
    MATCH_FIELDS,
    match_to_dict,
    match_to_row,
    transaction_to_dict,
    write_csv,
)
from .rules import Match, Rule


@dataclass(frozen=True, slots=True)
class ReconciliationResult:
    matched: tuple[Match, ...]
    unmatched_left: tuple[Transaction, ...]
    unmatched_right: tuple[Transaction, ...]

    @property
    def summary(self) -> dict[str, int]:
        return {
            "matched": len(self.matched),
            "unmatched_left": len(self.unmatched_left),
            "unmatched_right": len(self.unmatched_right),
        }

    def to_dict(self) -> dict[str, object]:
        return {
            "summary": self.summary,
            "matched": [match_to_dict(m) for m in self.matched],
            "unmatched_left": [transaction_to_dict(t) for t in self.unmatched_left],
            "unmatched_right": [transaction_to_dict(t) for t in self.unmatched_right],
        }

    def to_json(self, path: str | Path) -> None:
        text = json.dumps(self.to_dict(), ensure_ascii=False, indent=2)
        Path(path).write_text(text, encoding="utf-8")

    def breaks_to_csv(self, path: str | Path, delimiter: str = ",") -> None:
        rows = [
            {"side": "ledger", **transaction_to_dict(t)} for t in self.unmatched_left
        ] + [
            {"side": "statement", **transaction_to_dict(t)}
            for t in self.unmatched_right
        ]
        write_csv(path, BREAK_FIELDS, rows, delimiter)

    def matches_to_csv(self, path: str | Path, delimiter: str = ",") -> None:
        rows = [match_to_row(m) for m in self.matched]
        write_csv(path, MATCH_FIELDS, rows, delimiter)


class Reconciler:
    def __init__(self, rules: Sequence[Rule]) -> None:
        if not rules:
            raise ValueError("ən azı bir qayda verilməlidir")
        self._rules = tuple(rules)

    def run(
        self, left: Iterable[Transaction], right: Iterable[Transaction]
    ) -> ReconciliationResult:
        remaining_left = list(left)
        remaining_right = list(right)
        matches: list[Match] = []

        for rule in self._rules:
            still_unmatched: list[Transaction] = []
            for tx in remaining_left:
                match = rule.find_match(tx, remaining_right)
                if match is None:
                    still_unmatched.append(tx)
                else:
                    matches.append(match)
                    remaining_right.remove(match.right)
            remaining_left = still_unmatched

        return ReconciliationResult(
            matched=tuple(matches),
            unmatched_left=tuple(remaining_left),
            unmatched_right=tuple(remaining_right),
        )