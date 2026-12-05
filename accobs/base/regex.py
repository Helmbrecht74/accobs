"""
Regular expressions over symbols, compiled to complete DFAs.

The paper specifies observers and deciders by regular expressions. Here
these are written over *symbols* in the default notation of
:mod:`accobs.base.notation`, with these operators:

==============  =====================================================
``x y``         concatenation (whitespace between symbols is optional)
``x | y``       alternative
``x*``          Kleene star
``x+``          one or more
``x?``          optional
``( … )``       grouping; ``()`` is the empty word
``{a, b, q1}``  any one of the listed symbols
``{^a, b}``     any symbol of the alphabet except the listed ones
``.``           any symbol of the alphabet
==============  =====================================================

Example 4.1 of the paper: the decider ``3((1*3)|(2*4))*5`` over the
alphabet ``{1, …, 6}``, the observer class ``a+A+`` over ``{a, A, B}``.

Every symbol used in a pattern must belong to the alphabet the pattern is
compiled against; this catches typos early.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, FrozenSet, List, Tuple

from accobs.base.exceptions import PatternError
from accobs.base.notation import Symbol, parse_word, _TOKEN_RE

_SPECIAL = set("()|*+?.")


@dataclass(frozen=True)
class CompiledDFA:
    """A complete DFA with states ``0 … n-1`` and initial state ``0``."""

    alphabet: FrozenSet[Symbol]
    transitions: Dict[int, Dict[Symbol, int]]
    final_states: FrozenSet[int]
    initial_state: int = 0

    @property
    def states(self) -> FrozenSet[int]:
        return frozenset(self.transitions)

    def accepts(self, word) -> bool:
        state = self.initial_state
        for symbol in word:
            state = self.transitions[state][symbol]
        return state in self.final_states


# --------------------------------------------------------------------------
# Parsing


def _tokenize(pattern: str, alphabet: FrozenSet[Symbol]) -> List[Tuple[str, object]]:
    """Split a pattern into operator tokens and symbol-set tokens."""
    tokens: List[Tuple[str, object]] = []
    position = 0
    while position < len(pattern):
        char = pattern[position]
        if char.isspace():
            position += 1
        elif char in _SPECIAL:
            if char == ".":
                tokens.append(("set", alphabet))
            else:
                tokens.append((char, None))
            position += 1
        elif char == "{":
            end = pattern.find("}", position)
            if end < 0:
                raise PatternError(f"Unclosed '{{' at position {position} in {pattern!r}.")
            content = pattern[position + 1 : end].strip()
            negated = content.startswith("^")
            if negated:
                content = content[1:]
            symbols = frozenset(parse_word(content.replace(",", " ")))
            _check_known(symbols, alphabet, pattern)
            tokens.append(("set", alphabet - symbols if negated else symbols))
            position = end + 1
        else:
            match = _TOKEN_RE.match(pattern, position)
            if match is None:
                raise PatternError(
                    f"Unexpected character {char!r} at position {position} in {pattern!r}."
                )
            symbol = match.group()
            _check_known({symbol}, alphabet, pattern)
            tokens.append(("set", frozenset({symbol})))
            position = match.end()
    return tokens


def _check_known(symbols, alphabet, pattern):
    unknown = set(symbols) - alphabet
    if unknown:
        raise PatternError(
            f"Pattern {pattern!r} uses symbols not in the alphabet: {sorted(unknown)}."
        )


class _Parser:
    """Recursive-descent parser producing a small AST of tuples:
    ``("set", symbols)``, ``("eps",)``, ``("cat", a, b)``, ``("alt", a, b)``,
    ``("star", a)``."""

    def __init__(self, tokens, pattern):
        self.tokens = tokens
        self.position = 0
        self.pattern = pattern

    def peek(self):
        if self.position < len(self.tokens):
            return self.tokens[self.position][0]
        return None

    def take(self):
        token = self.tokens[self.position]
        self.position += 1
        return token

    def parse(self):
        node = self.alternative()
        if self.peek() is not None:
            raise PatternError(f"Unexpected {self.peek()!r} in pattern {self.pattern!r}.")
        return node

    def alternative(self):
        node = self.concatenation()
        while self.peek() == "|":
            self.take()
            node = ("alt", node, self.concatenation())
        return node

    def concatenation(self):
        node = ("eps",)
        while self.peek() in ("set", "("):
            item = self.repetition()
            node = item if node == ("eps",) else ("cat", node, item)
        return node

    def repetition(self):
        node = self.atom()
        while self.peek() in ("*", "+", "?"):
            operator = self.take()[0]
            if operator == "*":
                node = ("star", node)
            elif operator == "+":
                node = ("cat", node, ("star", node))
            else:
                node = ("alt", node, ("eps",))
        return node

    def atom(self):
        kind, value = self.take()
        if kind == "set":
            return ("set", value)
        # kind == "("
        node = self.alternative()
        if self.peek() != ")":
            raise PatternError(f"Missing ')' in pattern {self.pattern!r}.")
        self.take()
        return node


# --------------------------------------------------------------------------
# Thompson NFA and subset construction


class _NFA:
    def __init__(self):
        self.epsilon: List[List[int]] = []
        self.edges: List[List[Tuple[FrozenSet[Symbol], int]]] = []

    def new_state(self) -> int:
        self.epsilon.append([])
        self.edges.append([])
        return len(self.epsilon) - 1

    def build(self, node) -> Tuple[int, int]:
        kind = node[0]
        start, end = self.new_state(), self.new_state()
        if kind == "eps":
            self.epsilon[start].append(end)
        elif kind == "set":
            self.edges[start].append((node[1], end))
        elif kind == "cat":
            s1, e1 = self.build(node[1])
            s2, e2 = self.build(node[2])
            self.epsilon[start].append(s1)
            self.epsilon[e1].append(s2)
            self.epsilon[e2].append(end)
        elif kind == "alt":
            for child in node[1:]:
                s, e = self.build(child)
                self.epsilon[start].append(s)
                self.epsilon[e].append(end)
        elif kind == "star":
            s, e = self.build(node[1])
            self.epsilon[start] += [s, end]
            self.epsilon[e] += [s, end]
        return start, end

    def closure(self, states) -> FrozenSet[int]:
        stack = list(states)
        seen = set(states)
        while stack:
            for target in self.epsilon[stack.pop()]:
                if target not in seen:
                    seen.add(target)
                    stack.append(target)
        return frozenset(seen)


def compile_pattern(pattern: str, alphabet) -> CompiledDFA:
    """Compile a regular expression over symbols into a complete DFA over
    ``alphabet``."""
    alphabet = frozenset(alphabet)
    ast = _Parser(_tokenize(pattern, alphabet), pattern).parse()
    nfa = _NFA()
    nfa_start, nfa_end = nfa.build(ast)

    ordered_alphabet = sorted(alphabet)
    start = nfa.closure([nfa_start])
    numbering = {start: 0}
    worklist = [start]
    transitions: Dict[int, Dict[Symbol, int]] = {}
    while worklist:
        current = worklist.pop(0)
        row = {}
        for symbol in ordered_alphabet:
            targets = [
                target
                for state in current
                for symbols, target in nfa.edges[state]
                if symbol in symbols
            ]
            successor = nfa.closure(targets)
            if successor not in numbering:
                numbering[successor] = len(numbering)
                worklist.append(successor)
            row[symbol] = numbering[successor]
        transitions[numbering[current]] = row
    finals = frozenset(number for subset, number in numbering.items() if nfa_end in subset)
    return CompiledDFA(alphabet, transitions, finals)
