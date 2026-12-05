"""
String-rewriting systems (Sect. 2 of the paper).
"""

from __future__ import annotations

from typing import Dict, FrozenSet, Iterable, Iterator, List, Mapping, Optional, Set, Tuple, Union

from accobs.base.exceptions import RuleError
from accobs.base.notation import Symbol, Word, WordLike, as_word, format_word, make_alphabet

Rule = Tuple[Word, Word]
RulesLike = Union[Mapping[WordLike, Iterable[WordLike]], Iterable[Tuple[WordLike, WordLike]]]


class SRS:
    """
    A string-rewriting system R over an alphabet Sigma.

    The rules can be given as a mapping from a left-hand side to an
    iterable of right-hand sides, or as an iterable of ``(l, r)`` pairs.
    Both sides are words: strings in the default notation or tuples of
    symbols. Example::

        SRS({"a": {"bb", "c"}, "q1a": {""}})   # a -> bb, a -> c, q1 a -> lambda

    Rules with an empty left-hand side are not allowed (Sect. 2 of the
    paper); deleting rules (empty right-hand side) are.

    The alphabet is derived from the symbols occurring in the rules unless
    it is given explicitly; an explicit alphabet must contain all of them.
    """

    def __init__(self, rules: RulesLike, alphabet: Optional[Iterable[Symbol]] = None):
        self.rules: FrozenSet[Rule] = frozenset(self._normalize_rules(rules))
        for left, _ in self.rules:
            if len(left) == 0:
                raise RuleError("Rules with an empty left-hand side are not allowed.")

        used = {symbol for left, right in self.rules for symbol in left + right}
        if alphabet is None:
            self.alphabet: FrozenSet[Symbol] = frozenset(used)
        else:
            self.alphabet = make_alphabet(alphabet)
            missing = used - self.alphabet
            if missing:
                raise RuleError(
                    f"The rules use symbols that are not in the alphabet: {sorted(missing)}."
                )

        # Rules indexed by the first symbol of their left-hand side.
        self._by_first_symbol: Dict[Symbol, List[Rule]] = {}
        for left, right in sorted(self.rules):
            self._by_first_symbol.setdefault(left[0], []).append((left, right))

        self.current_string: Word = ()

    @staticmethod
    def _normalize_rules(rules: RulesLike) -> Iterator[Rule]:
        if isinstance(rules, Mapping):
            for left, rights in rules.items():
                if isinstance(rights, str):
                    raise RuleError(
                        f"The right-hand sides for {left!r} must be a collection of words, "
                        f"not the single string {rights!r}."
                    )
                for right in rights:
                    yield as_word(left), as_word(right)
        else:
            for pair in rules:
                left, right = pair
                yield as_word(left), as_word(right)

    @property
    def rule_set(self) -> Dict[Word, FrozenSet[Word]]:
        """The rules as a mapping from left-hand sides to right-hand sides."""
        result: Dict[Word, Set[Word]] = {}
        for left, right in self.rules:
            result.setdefault(left, set()).add(right)
        return {left: frozenset(rights) for left, rights in result.items()}

    # ------------------------------------------------------------------
    # Rewriting

    def move_one(self, word: Optional[WordLike] = None) -> Set[Word]:
        """All words reachable from ``word`` in exactly one rewrite step.

        Without an argument, the word set by :meth:`set_start_string` is used.
        """
        base = self.current_string if word is None else as_word(word)
        results: Set[Word] = set()
        for position, symbol in enumerate(base):
            for left, right in self._by_first_symbol.get(symbol, ()):
                if base[position : position + len(left)] == left:
                    results.add(base[:position] + right + base[position + len(left) :])
        return results

    def successors(self, word: WordLike) -> List[Word]:
        """Like :meth:`move_one`, but as a sorted list (deterministic order)."""
        return sorted(self.move_one(word))

    def is_irreducible(self, word: WordLike) -> bool:
        """Whether no rule can be applied to ``word``, i.e. word is in IRR(R)."""
        base = as_word(word)
        for position, symbol in enumerate(base):
            for left, _ in self._by_first_symbol.get(symbol, ()):
                if base[position : position + len(left)] == left:
                    return False
        return True

    def evolutions(self, word: WordLike, max_steps: int) -> Iterator[Tuple[Word, ...]]:
        """Enumerate the evolutions in R(word) with at most ``max_steps``
        rewrite steps, in a deterministic order.

        An evolution is a sequence ``(w0, …, wn)`` with ``w0 => … => wn`` and
        ``wn`` irreducible.
        """
        start = as_word(word)

        def extend(path: List[Word]) -> Iterator[Tuple[Word, ...]]:
            successors = self.successors(path[-1])
            if not successors:
                yield tuple(path)
                return
            if len(path) - 1 >= max_steps:
                return
            for successor in successors:
                path.append(successor)
                yield from extend(path)
                path.pop()

        yield from extend([start])

    def set_start_string(self, start_string: WordLike) -> None:
        """Set the word used by :meth:`move_one` when called without argument."""
        self.current_string = as_word(start_string)

    # ------------------------------------------------------------------
    # Classes of systems (lengths are counted in symbols)

    def _all(self, condition) -> bool:
        return all(condition(len(left), len(right)) for left, right in self.rules)

    def is_painter(self) -> bool:
        """Every rule has |l| = 1 and |r| <= 1 (class PA)."""
        return self._all(lambda l, r: l == 1 and r <= 1)

    def is_context_free(self) -> bool:
        """Every rule has |l| <= 1 (class CF)."""
        return self._all(lambda l, r: l <= 1)

    def is_inverse_context_free(self) -> bool:
        """Every rule has |r| <= 1 (class InvCF)."""
        return self._all(lambda l, r: r <= 1)

    def is_monadic(self) -> bool:
        """Inverse context-free with |l| > |r| for every rule (class mon)."""
        return self._all(lambda l, r: r <= 1 and l > r)

    def is_non_increasing(self) -> bool:
        """Every rule has |l| >= |r| (class non-in). For such systems only
        finitely many words are reachable from any word."""
        return self._all(lambda l, r: l >= r)

    def terminating_symbols(self) -> FrozenSet[Symbol]:
        """Symbols that are not the left-hand side of any rule.

        For painter and context-free systems these are exactly the symbols
        that can never be rewritten.
        """
        return self.alphabet - {left[0] for left, _ in self.rules if len(left) == 1}

    def __repr__(self) -> str:
        rules = ", ".join(
            f"{format_word(left)}->{format_word(right) or 'λ'}" for left, right in sorted(self.rules)
        )
        return f"SRS({{{rules}}})"
