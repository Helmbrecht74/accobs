"""
Observers: monadic transducers (Sect. 4 of the paper).
"""

from __future__ import annotations

from typing import Dict, FrozenSet, Hashable, Iterable, Mapping, Optional, Sequence, Tuple

from accobs.base.exceptions import AutomatonDefinitionError
from accobs.base.notation import Symbol, Word, WordLike, as_symbol, as_word, make_alphabet
from accobs.base.regex import compile_pattern

State = Hashable


class Observer:
    """
    A monadic transducer O = (Z, Sigma, Psi, z0, delta, sigma): a complete,
    deterministic finite automaton whose states are labelled with output
    symbols. O(w) is the label of the state reached after reading w.

    :param states: the state set Z
    :param alphabet: the input alphabet Sigma
    :param transitions: ``transitions[state][symbol] -> state``; must be
        complete and deterministic
    :param output: ``output[state] -> symbol``, the labelling sigma
    :param initial_state: z0
    :param output_alphabet: Psi; defaults to the set of labels actually
        used. Give it explicitly if the decider's alphabet contains symbols
        the observer never outputs.
    """

    def __init__(
        self,
        states: Iterable[State],
        alphabet: Iterable[Symbol],
        transitions: Mapping[State, Mapping[Symbol, State]],
        output: Mapping[State, Symbol],
        initial_state: State,
        output_alphabet: Optional[Iterable[Symbol]] = None,
    ):
        self.states: FrozenSet[State] = frozenset(states)
        self.alphabet: FrozenSet[Symbol] = make_alphabet(alphabet)
        self.transitions: Dict[State, Dict[Symbol, State]] = {
            state: dict(row) for state, row in transitions.items()
        }
        self.output: Dict[State, Symbol] = {state: as_symbol(label) for state, label in output.items()}
        self.initial_state = initial_state

        labels = frozenset(self.output.values())
        if output_alphabet is None:
            self.output_alphabet: FrozenSet[Symbol] = labels
        else:
            self.output_alphabet = make_alphabet(output_alphabet)
            if not labels <= self.output_alphabet:
                raise AutomatonDefinitionError(
                    "The labels "
                    f"{sorted(labels - self.output_alphabet)} are not in the output alphabet."
                )
        self._validate()

    def _validate(self) -> None:
        if self.initial_state not in self.states:
            raise AutomatonDefinitionError(f"Initial state {self.initial_state!r} is not a state.")
        unknown = set(self.transitions) - self.states
        if unknown:
            raise AutomatonDefinitionError(f"Transitions are given for unknown states {unknown}.")
        for state in self.states:
            row = self.transitions.get(state, {})
            missing = self.alphabet - set(row)
            if missing:
                raise AutomatonDefinitionError(
                    f"The observer is not complete: no transition from {state!r} "
                    f"on {sorted(missing)}."
                )
            extra = set(row) - self.alphabet
            if extra:
                raise AutomatonDefinitionError(
                    f"Transitions from {state!r} use symbols not in the alphabet: {sorted(extra)}."
                )
            for symbol, target in row.items():
                if target not in self.states:
                    raise AutomatonDefinitionError(
                        f"Transition {state!r} --{symbol}--> {target!r} leads to an unknown state."
                    )
            if state not in self.output:
                raise AutomatonDefinitionError(f"State {state!r} has no output label.")

    def step(self, state: State, symbol: Symbol) -> State:
        """One transition of the automaton."""
        return self.transitions[state][symbol]

    def run_on_string(self, word: WordLike) -> Symbol:
        """O(w): the label of the state reached after reading ``word``."""
        state = self.initial_state
        for symbol in as_word(word):
            state = self.transitions[state][symbol]
        return self.output[state]

    def observe(self, sequence: Iterable[WordLike]) -> Word:
        """O(w1, …, wn) = O(w1)⋯O(wn), as a word over the output alphabet."""
        return tuple(self.run_on_string(word) for word in sequence)

    @classmethod
    def from_patterns(
        cls,
        alphabet: Iterable[Symbol],
        patterns: Sequence[Tuple[str, Symbol]],
        default: Symbol,
        output_alphabet: Optional[Iterable[Symbol]] = None,
    ) -> "Observer":
        """Build an observer the way the paper writes them: an ordered list
        of ``(pattern, output)`` pairs and a default output. O(w) is the
        output of the first pattern that matches the whole of w, or
        ``default`` if none does.

        Patterns are regular expressions over symbols (see
        :mod:`accobs.base.regex`). The result is a genuine monadic
        transducer, obtained as the product of the patterns' DFAs.
        """
        alphabet = make_alphabet(alphabet)
        dfas = [compile_pattern(pattern, alphabet) for pattern, _ in patterns]
        outputs = [as_symbol(output) for _, output in patterns]
        ordered_alphabet = sorted(alphabet)

        def label(product_state):
            for dfa, component, output in zip(dfas, product_state, outputs):
                if component in dfa.final_states:
                    return output
            return default

        start = tuple(dfa.initial_state for dfa in dfas)
        numbering = {start: 0}
        worklist = [start]
        transitions: Dict[int, Dict[Symbol, int]] = {}
        output: Dict[int, Symbol] = {}
        while worklist:
            current = worklist.pop(0)
            row = {}
            for symbol in ordered_alphabet:
                successor = tuple(
                    dfa.transitions[component][symbol] for dfa, component in zip(dfas, current)
                )
                if successor not in numbering:
                    numbering[successor] = len(numbering)
                    worklist.append(successor)
                row[symbol] = numbering[successor]
            transitions[numbering[current]] = row
            output[numbering[current]] = label(current)

        if output_alphabet is None:
            output_alphabet = set(outputs) | {as_symbol(default)}
        return cls(range(len(numbering)), alphabet, transitions, output, 0, output_alphabet)

    def __repr__(self) -> str:
        return (
            f"Observer({len(self.states)} states, alphabet={sorted(self.alphabet)}, "
            f"output_alphabet={sorted(self.output_alphabet)})"
        )
