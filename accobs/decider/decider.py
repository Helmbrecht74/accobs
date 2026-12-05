"""
Deciders: deterministic finite automata over the observer's output alphabet.
"""

from __future__ import annotations

from typing import Dict, FrozenSet, Hashable, Iterable, Mapping, Optional

from accobs.base.exceptions import AutomatonDefinitionError
from accobs.base.notation import Symbol, WordLike, as_word, make_alphabet
from accobs.base.regex import compile_pattern

State = Hashable


class Decider:
    """
    A deterministic finite automaton D over the alphabet Psi.

    :param states: the state set
    :param alphabet: the input alphabet Psi
    :param transitions: ``transitions[state][symbol] -> state``. May be
        partial; a missing transition rejects.
    :param final_states: the accepting states
    :param initial_state: the initial state
    """

    def __init__(
        self,
        states: Iterable[State],
        alphabet: Iterable[Symbol],
        transitions: Mapping[State, Mapping[Symbol, State]],
        final_states: Iterable[State],
        initial_state: State,
    ):
        self.states: FrozenSet[State] = frozenset(states)
        self.alphabet: FrozenSet[Symbol] = make_alphabet(alphabet)
        self.transitions: Dict[State, Dict[Symbol, State]] = {
            state: dict(row) for state, row in transitions.items()
        }
        self.final_states: FrozenSet[State] = frozenset(final_states)
        self.initial_state = initial_state
        self._validate()
        self._dead_states: FrozenSet[State] = self._compute_dead_states()

    def _validate(self) -> None:
        if self.initial_state not in self.states:
            raise AutomatonDefinitionError(f"Initial state {self.initial_state!r} is not a state.")
        if not self.final_states <= self.states:
            raise AutomatonDefinitionError(
                f"Final states {set(self.final_states - self.states)} are not states."
            )
        for state, row in self.transitions.items():
            if state not in self.states:
                raise AutomatonDefinitionError(f"Transitions are given for unknown state {state!r}.")
            for symbol, target in row.items():
                if symbol not in self.alphabet:
                    raise AutomatonDefinitionError(
                        f"Transition from {state!r} uses symbol {symbol!r} not in the alphabet."
                    )
                if target not in self.states:
                    raise AutomatonDefinitionError(
                        f"Transition {state!r} --{symbol}--> {target!r} leads to an unknown state."
                    )

    def _compute_dead_states(self) -> FrozenSet[State]:
        """States from which no final state can be reached (backward search)."""
        predecessors: Dict[State, set] = {state: set() for state in self.states}
        for state, row in self.transitions.items():
            for target in row.values():
                predecessors[target].add(state)
        alive = set(self.final_states)
        stack = list(alive)
        while stack:
            for predecessor in predecessors[stack.pop()]:
                if predecessor not in alive:
                    alive.add(predecessor)
                    stack.append(predecessor)
        return self.states - alive

    def dead_states(self) -> FrozenSet[State]:
        """The states from which no final state can be reached."""
        return self._dead_states

    def is_dead(self, state: Optional[State]) -> bool:
        """Whether ``state`` can no longer lead to acceptance; ``None``
        stands for the implicit dead state of a missing transition."""
        return state is None or state in self._dead_states

    def step(self, state: State, symbol: Symbol) -> Optional[State]:
        """The successor state, or ``None`` if the transition is undefined."""
        return self.transitions.get(state, {}).get(symbol)

    def run_on_string(self, word: WordLike) -> bool:
        """D(x): whether the decider accepts ``word``."""
        state = self.initial_state
        for symbol in as_word(word):
            state = self.step(state, symbol)
            if state is None:
                return False
        return state in self.final_states

    @classmethod
    def from_regex(cls, pattern: str, alphabet: Iterable[Symbol]) -> "Decider":
        """Build a decider accepting the language of a regular expression
        over symbols (see :mod:`accobs.base.regex`), e.g.
        ``Decider.from_regex("3((1*3)|(2*4))*5", "123456")``."""
        dfa = compile_pattern(pattern, make_alphabet(alphabet))
        return cls(dfa.states, dfa.alphabet, dfa.transitions, dfa.final_states, dfa.initial_state)

    def __repr__(self) -> str:
        return (
            f"Decider({len(self.states)} states, alphabet={sorted(self.alphabet)}, "
            f"{len(self.final_states)} final)"
        )
