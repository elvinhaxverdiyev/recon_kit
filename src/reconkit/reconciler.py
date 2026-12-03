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


def _supports_global(rule: Rule) -> bool:
    return type(rule).score is not Rule.score


def _signature(tx: Transaction) -> tuple:
    """id xaric bütün sahələr: eyni signature-lı sətirlər bir-birini əvəz edir."""
    return (
        tx.date,
        tx.amount,
        tx.currency,
        tx.direction,
        tx.reference,
        tx.description,
    )


def _assign_globally(
    rule: Rule,
    left: Sequence[Transaction],
    right: Sequence[Transaction],
) -> list[tuple[int, int, Match]]:
    """Qayda üçün qlobal ən yaxşı cütləşməni tapır.

    Ən yaxşı (ən kiçik) açardan başlayır. Eyni açar səviyyəsində:

    * cüt birmənalıdırsa (rəqiblər yalnız id-si fərqli, məzmunca eyni
      sətirlərdir), id sırası ilə cütləşdirilir;
    * əks halda cüt qeyri-müəyyəndir və iştirakçıları bu qayda üçün
      kənarlaşdırılır (səhv seçim etməkdənsə, break saxlanılır).

    Nəticə girişin sırasından asılı deyil.
    """
    pairs: list[tuple[tuple, int, int]] = []

    for li, lt in enumerate(left):
        for ri, rt in enumerate(right):
            key = rule.score(lt, rt)
            if key is not None:
                pairs.append((key, li, ri))

    chosen: list[tuple[int, int, Match]] = []

    while pairs:
        best_key = min(pair[0] for pair in pairs)
        group = [pair for pair in pairs if pair[0] == best_key]

        # Hər sağ sətirin rəqib sol signature-ları və əksinə.
        left_sigs_of_right: dict[int, set[tuple]] = {}
        right_sigs_of_left: dict[int, set[tuple]] = {}
        for _, li, ri in group:
            left_sigs_of_right.setdefault(ri, set()).add(_signature(left[li]))
            right_sigs_of_left.setdefault(li, set()).add(_signature(right[ri]))

        clear: list[tuple[tuple, int, int]] = []
        blocked_left: set[int] = set()
        blocked_right: set[int] = set()

        for pair in group:
            _, li, ri = pair
            if (
                len(left_sigs_of_right[ri]) == 1
                and len(right_sigs_of_left[li]) == 1
            ):
                clear.append(pair)
            else:
                blocked_left.add(li)
                blocked_right.add(ri)

        clear.sort(key=lambda p: (left[p[1]].id, right[p[2]].id, p[1], p[2]))

        taken_left: set[int] = set()
        taken_right: set[int] = set()

        for key, li, ri in clear:
            if li in taken_left or ri in taken_right:
                continue
            taken_left.add(li)
            taken_right.add(ri)
            chosen.append((li, ri, rule.make_match(left[li], right[ri], key)))

        gone_left = taken_left | blocked_left
        gone_right = taken_right | blocked_right

        pairs = [
            pair
            for pair in pairs
            if pair[1] not in gone_left and pair[2] not in gone_right
        ]

    chosen.sort(key=lambda item: item[0])
    return chosen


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
            if _supports_global(rule):
                chosen = _assign_globally(rule, remaining_left, remaining_right)
                matched_left = {li for li, _, _ in chosen}
                matched_right = {ri for _, ri, _ in chosen}
                matches.extend(m for _, _, m in chosen)
                remaining_left = [
                    t for i, t in enumerate(remaining_left)
                    if i not in matched_left
                ]
                remaining_right = [
                    t for i, t in enumerate(remaining_right)
                    if i not in matched_right
                ]
                continue

            # Köhnə üslubda yazılmış xüsusi qaydalar üçün ardıcıl rejim.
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