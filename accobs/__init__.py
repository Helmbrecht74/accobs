"""
accobs: simulation of accepting rewriting/observer systems.

Based on M. Cavaliere, P. Leupold: Observation of String-Rewriting Systems.
Fundamenta Informaticae 74 (2006) 447-462.

Example (Example 4.1 of the paper, words of length 2^n)::

    from accobs import SRS, Observer, Decider, ROSystem

    srs = SRS({"aa": {"A"}, "AA": {"a"}, "A": {"B"}, "a": {"B"}})
    observer = Observer.from_patterns(
        "aAB",
        [("a+A+", "1"), ("A+a+", "2"), ("a+", "3"), ("A+", "4"), ("B", "5")],
        default="6",
    )
    decider = Decider.from_regex("3((1*3)|(2*4))*5", "123456")
    system = ROSystem(srs, observer, decider, input_alphabet="a")
    system.accepts("aaaa")   # True
"""

from accobs.acceptor.acceptor import Result, ROSystem, Status
from accobs.base.exceptions import (
    AccobsError,
    AlphabetsIncompatibleError,
    AutomatonDefinitionError,
    ConfigStringError,
    PatternError,
    RuleError,
    StateFormatError,
)
from accobs.base.notation import Symbol, Word, as_word, format_word, make_alphabet, parse_word
from accobs.base.regex import compile_pattern
from accobs.decider.decider import Decider
from accobs.observer.observer import Observer
from accobs.srs.srs import SRS

__all__ = [
    "SRS", "Observer", "Decider", "ROSystem", "Result", "Status",
    "Symbol", "Word", "parse_word", "format_word", "as_word", "make_alphabet", "compile_pattern",
    "AccobsError", "AlphabetsIncompatibleError", "AutomatonDefinitionError", "ConfigStringError",
    "PatternError", "RuleError", "StateFormatError",
]
