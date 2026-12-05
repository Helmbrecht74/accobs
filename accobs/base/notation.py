"""
Symbols, words and their notation as strings.

A *symbol* is a non-empty ``str`` such as ``a``, ``q1``, ``A'`` or ``[ca]``.
A *word* is a tuple of symbols; the empty word (lambda) is ``()``.

Words can be written as strings in the default notation, which is a
concatenation of tokens. Each token is one of

* a letter, followed by optional digits and optional primes:
  ``a``, ``q1``, ``q12'``;
* a single digit, followed by optional primes: ``1``, ``3'``
  (so ``123`` is three symbols, while ``q123`` is one);
* a bracketed name without nested brackets: ``[ca]``, ``[q0,a]``.

Whitespace between tokens is ignored. The tokens are self-delimiting, so
``aq1q12[ca]b'`` reads unambiguously as ``a``, ``q1``, ``q12``, ``[ca]``,
``b'``.
"""

from __future__ import annotations

import re
from typing import Iterable, Tuple, Union

from accobs.base.exceptions import ConfigStringError

Symbol = str
Word = Tuple[Symbol, ...]
WordLike = Union[str, Iterable[Symbol]]

TOKEN_PATTERN = r"\[[^\[\]\s]+\]|[^\W\d_][0-9]*'*|[0-9]'*"
_TOKEN_RE = re.compile(TOKEN_PATTERN)
_WHITESPACE_RE = re.compile(r"\s*")


def parse_word(text: str) -> Word:
    """Read a word written in the default notation."""
    symbols = []
    position = _WHITESPACE_RE.match(text, 0).end()
    while position < len(text):
        match = _TOKEN_RE.match(text, position)
        if match is None:
            raise ConfigStringError(
                f"Cannot read {text!r} as a word: no symbol starts at "
                f"position {position} ({text[position:]!r})."
            )
        symbols.append(match.group())
        position = _WHITESPACE_RE.match(text, match.end()).end()
    return tuple(symbols)


def format_word(word: Iterable[Symbol], separator: str = "") -> str:
    """Write a word as a string; the inverse of :func:`parse_word` for
    words whose symbols fit the notation."""
    return separator.join(word)


def is_notation_symbol(symbol: str) -> bool:
    """Whether ``symbol`` is a single token of the default notation."""
    return _TOKEN_RE.fullmatch(symbol) is not None


def as_word(value: WordLike) -> Word:
    """Convert a string (parsed with the default notation) or an iterable
    of symbols into a word."""
    if isinstance(value, str):
        return parse_word(value)
    word = tuple(value)
    for symbol in word:
        if not isinstance(symbol, str) or symbol == "":
            raise ConfigStringError(
                f"Symbols must be non-empty strings, got {symbol!r} in {value!r}."
            )
    return word


def as_symbol(value: str) -> Symbol:
    """Check that ``value`` can be used as a symbol and return it."""
    if not isinstance(value, str) or value == "":
        raise ConfigStringError(f"Symbols must be non-empty strings, got {value!r}.")
    return value


def make_alphabet(value: Union[str, Iterable[Symbol]]) -> frozenset:
    """Build an alphabet.

    A string is parsed with the default notation (``"abq1"`` gives
    ``{a, b, q1}``); any other iterable is taken as a collection of symbols
    as they are (``{"q1", "a"}`` is a two-symbol alphabet).
    """
    if isinstance(value, str):
        return frozenset(parse_word(value))
    return frozenset(as_symbol(symbol) for symbol in value)
