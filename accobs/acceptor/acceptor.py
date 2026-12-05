"""
Rewriting/observer systems (Definition 4.1 of the paper).
"""

from __future__ import annotations

import enum
import logging
from collections import deque
from dataclasses import dataclass
from typing import Dict, FrozenSet, Hashable, Iterable, Optional, Tuple

from accobs.base.exceptions import AlphabetsIncompatibleError
from accobs.base.notation import Symbol, Word, WordLike, as_word, format_word, make_alphabet
from accobs.decider.decider import Decider
from accobs.observer.observer import Observer
from accobs.srs.srs import SRS

logger = logging.getLogger(__name__)

_Configuration = Tuple[Word, Hashable]  # (current word, decider state)


class Status(enum.Enum):
    """Outcome of a simulation."""

    ACCEPTED = "accepted"
    """An evolution with an accepted observation was found."""
    REJECTED = "rejected"
    """The search was exhaustive and found no such evolution: a definite no."""
    UNDECIDED = "undecided"
    """A resource limit was reached before the search could finish."""


@dataclass(frozen=True)
class Result:
    """The result of :meth:`ROSystem.run_on_string`."""

    status: Status
    evolution: Optional[Tuple[Word, ...]]
    """For ACCEPTED: the witnessing evolution (w0, …, wn)."""
    observation: Optional[Word]
    """For ACCEPTED: the observation O(w0, …, wn) of the evolution."""
    configurations_explored: int
    max_depth: int
    """The largest number of rewrite steps reached by the search."""
    limit_reached: Optional[str] = None
    """``"max_steps"`` or ``"max_configurations"`` if a limit cut the search short."""

    @property
    def accepted(self) -> Optional[bool]:
        """True, False, or None for undecided."""
        if self.status is Status.UNDECIDED:
            return None
        return self.status is Status.ACCEPTED

    def __str__(self) -> str:
        text = f"{self.status.value} ({self.configurations_explored} configurations, depth {self.max_depth}"
        if self.limit_reached:
            text += f", limit {self.limit_reached} reached"
        text += ")"
        if self.evolution is not None:
            steps = " => ".join(format_word(word) or "λ" for word in self.evolution)
            text += f"\n  evolution:   {steps}\n  observation: {format_word(self.observation, ' ')}"
        return text


class ROSystem:
    """
    A rewriting/observer system Omega = (Delta, R, O, D).

    It accepts a word w over Delta if some evolution s of R starting at w
    (a rewriting sequence ending in an irreducible word) has an observation
    O(s) that the decider D accepts.

    The interfaces are checked exactly, as in Definition 4.1:
    Delta ⊆ Sigma, the observer reads exactly Sigma, and the observer's
    output alphabet is exactly the decider's alphabet.

    :param srs: the string-rewriting system R over Sigma
    :param observer: the observer O
    :param decider: the decider D
    :param input_alphabet: Delta; defaults to Sigma
    """

    def __init__(
        self,
        srs: SRS,
        observer: Observer,
        decider: Decider,
        input_alphabet: Optional[Iterable[Symbol]] = None,
    ):
        self.srs = srs
        self.observer = observer
        self.decider = decider
        self.input_alphabet: FrozenSet[Symbol] = (
            srs.alphabet if input_alphabet is None else make_alphabet(input_alphabet)
        )
        self.check_validity()

    def check_validity(self) -> None:
        """Raise :class:`AlphabetsIncompatibleError` if the components do
        not fit together."""
        sigma = self.srs.alphabet
        if not self.input_alphabet <= sigma:
            raise AlphabetsIncompatibleError(
                "The input alphabet is not contained in the SRS alphabet; extra symbols: "
                f"{sorted(self.input_alphabet - sigma)}."
            )
        if self.observer.alphabet != sigma:
            raise AlphabetsIncompatibleError(
                "The observer's input alphabet differs from the SRS alphabet: "
                + _difference(self.observer.alphabet, sigma, "observer", "SRS")
            )
        if self.observer.output_alphabet != self.decider.alphabet:
            raise AlphabetsIncompatibleError(
                "The observer's output alphabet differs from the decider's alphabet: "
                + _difference(self.observer.output_alphabet, self.decider.alphabet, "observer", "decider")
            )

    def run_on_string(
        self,
        word: WordLike,
        max_steps: int = 1000,
        max_configurations: int = 1_000_000,
    ) -> Result:
        """
        Search for an evolution of ``word`` whose observation the decider
        accepts.

        The search is breadth-first over configurations (current word,
        decider state); the decider reads the observations as they are
        made. Each configuration is explored once. This makes the search
        complete up to ``max_steps`` rewrite steps, and it terminates with a
        definite answer whenever only finitely many words are reachable
        (e.g. for non-increasing systems).

        :param max_steps: the maximal number of rewrite steps of an evolution
        :param max_configurations: the maximal number of distinct
            configurations to store
        """
        start_word = as_word(word)
        foreign = set(start_word) - self.input_alphabet
        if foreign:
            raise AlphabetsIncompatibleError(
                f"The input word uses symbols outside the input alphabet: {sorted(foreign)}."
            )

        observation_cache: Dict[Word, Symbol] = {}

        def observe(w: Word) -> Symbol:
            if w not in observation_cache:
                observation_cache[w] = self.observer.run_on_string(w)
            return observation_cache[w]

        decider = self.decider
        first_state = decider.step(decider.initial_state, observe(start_word))
        if decider.is_dead(first_state):
            return Result(Status.REJECTED, None, None, 0, 0)

        start: _Configuration = (start_word, first_state)
        parent: Dict[_Configuration, Optional[_Configuration]] = {start: None}
        queue = deque([(start, 0)])
        explored = 0
        max_depth = 0
        limit_reached: Optional[str] = None

        while queue:
            configuration, depth = queue.popleft()
            current_word, state = configuration
            explored += 1
            max_depth = max(max_depth, depth)

            successors = self.srs.successors(current_word)
            if not successors:  # irreducible: the evolution ends here
                if state in decider.final_states:
                    evolution = self._trace_back(parent, configuration)
                    logger.debug("accepted %r after %d configurations", start_word, explored)
                    return Result(
                        Status.ACCEPTED,
                        evolution,
                        tuple(observe(w) for w in evolution),
                        explored,
                        max_depth,
                    )
                continue

            if depth >= max_steps:
                limit_reached = "max_steps"
                continue

            for successor in successors:
                next_state = decider.step(state, observe(successor))
                if decider.is_dead(next_state):
                    continue
                next_configuration = (successor, next_state)
                if next_configuration in parent:
                    continue
                if len(parent) >= max_configurations:
                    limit_reached = "max_configurations"
                    queue.clear()
                    break
                parent[next_configuration] = configuration
                queue.append((next_configuration, depth + 1))

        status = Status.REJECTED if limit_reached is None else Status.UNDECIDED
        logger.debug("%s %r after %d configurations", status.value, start_word, explored)
        return Result(status, None, None, explored, max_depth, limit_reached)

    def accepts(self, word: WordLike, **limits) -> Optional[bool]:
        """True if ``word`` is accepted, False if it is definitely rejected,
        None if a limit was reached first. Takes the same limits as
        :meth:`run_on_string`."""
        return self.run_on_string(word, **limits).accepted

    @staticmethod
    def _trace_back(parent, configuration) -> Tuple[Word, ...]:
        words = []
        while configuration is not None:
            words.append(configuration[0])
            configuration = parent[configuration]
        return tuple(reversed(words))

    def __repr__(self) -> str:
        return f"ROSystem({self.srs!r}, {self.observer!r}, {self.decider!r})"


def _difference(first, second, first_name, second_name) -> str:
    parts = []
    if first - second:
        parts.append(f"only in {first_name}: {sorted(first - second)}")
    if second - first:
        parts.append(f"only in {second_name}: {sorted(second - first)}")
    return "; ".join(parts) + "."
