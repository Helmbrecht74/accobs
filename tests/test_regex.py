import pytest

from accobs import PatternError, compile_pattern, parse_word

ALPHABET = {"a", "b", "q1", "1", "2"}


@pytest.mark.parametrize(
    "pattern, accepted, rejected",
    [
        ("a", ["a"], ["", "b", "aa"]),
        ("ab", ["ab"], ["a", "ba"]),
        ("a|b", ["a", "b"], ["", "ab"]),
        ("a*", ["", "a", "aaa"], ["b"]),
        ("a+", ["a", "aa"], [""]),
        ("a?b", ["b", "ab"], ["aab"]),
        ("(ab)*", ["", "ab", "abab"], ["aba"]),
        ("q1+", ["q1", "q1q1"], ["", "a"]),
        ("{a, q1}b", ["ab", "q1b"], ["bb"]),
        ("{^a}*", ["", "b q1 1 2"], ["a", "ba"]),
        (".a", ["aa", "q1a"], ["a"]),
        ("(a|)b", ["b", "ab"], ["aab"]),
        ("()", [""], ["a"]),
        ("1(2*1)*", ["1", "121", "12211"], ["2", "12"]),
    ],
)
def test_compile_pattern(pattern, accepted, rejected):
    dfa = compile_pattern(pattern, ALPHABET)
    for word in accepted:
        assert dfa.accepts(parse_word(word)), word
    for word in rejected:
        assert not dfa.accepts(parse_word(word)), word


def test_dfa_is_complete():
    dfa = compile_pattern("ab", ALPHABET)
    for state in dfa.states:
        assert set(dfa.transitions[state]) == ALPHABET


@pytest.mark.parametrize("pattern", ["c", "(a", "a)", "{a", "*", "a|*", "{c}"])
def test_invalid_patterns(pattern):
    with pytest.raises(PatternError):
        compile_pattern(pattern, ALPHABET)
