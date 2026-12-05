"""
Exceptions raised by the accobs package.

All of them derive from :class:`AccobsError`, so ``except AccobsError``
catches every error the library raises on purpose.
"""


class AccobsError(Exception):
    """Base class for all errors raised by the accobs package."""


class StateFormatError(AccobsError):
    """A state of an automaton is malformed or unknown."""


class ConfigStringError(AccobsError):
    """A string cannot be read as a word in the symbol notation."""


class PatternError(ConfigStringError):
    """A regular expression over symbols is malformed or uses unknown symbols."""


class AlphabetsIncompatibleError(AccobsError):
    """The alphabets of the components of an RO system do not fit together,
    or an input word uses symbols outside the input alphabet."""


class RuleError(AccobsError):
    """A rewriting rule is not allowed, e.g. it has an empty left-hand side,
    or it uses symbols outside the declared alphabet."""


class AutomatonDefinitionError(AccobsError):
    """The definition of an observer or decider is inconsistent, e.g. an
    observer's transition function is not complete."""
