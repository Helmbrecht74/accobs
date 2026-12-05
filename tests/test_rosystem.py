"""Tests of rewriting/observer systems, mostly the examples of the paper."""

from itertools import product

import pytest

from accobs import (
    SRS,
    AlphabetsIncompatibleError,
    Decider,
    Observer,
    ROSystem,
    Status,
)

# ---------------------------------------------------------------- helpers


def trivial_observer(alphabet, output="x"):
    """An observer that maps every word to the same symbol."""
    return Observer({0}, alphabet, {0: {s: 0 for s in alphabet}}, {0: output}, 0)


def all_words(alphabet, max_length):
    for length in range(max_length + 1):
        for letters in product(sorted(alphabet), repeat=length):
            yield letters


# ---------------------------------------------------------------- Example 4.1 (T2)

POWER_RULES = {"aa": {"A"}, "AA": {"a"}, "A": {"B"}, "a": {"B"}}
POWER_CLASSES = [("a+A+", "1"), ("A+a+", "2"), ("a+", "3"), ("A+", "4"), ("B", "5")]


def powers_of_two_as_in_paper(decider_pattern="3((1*3)|(2*4))*5"):
    observer = Observer.from_patterns("aAB", POWER_CLASSES, default="6")
    decider = Decider.from_regex(decider_pattern, "123456")
    return ROSystem(SRS(POWER_RULES), observer, decider, input_alphabet="a")


def powers_of_two_corrected(exclude_one=False):
    """Example 4.1 with an observer that also reports the parity of the
    number of newly created letters. A forward (halving) step flips that
    parity and a backward step keeps it, so the decider can require that
    the phases a -> A and A -> a alternate and never go backwards.
    With ``exclude_one`` at least one halving phase is required, which
    gives exactly {a^(2^n) : n >= 1}, the language claimed in the paper."""
    observer = Observer.from_patterns(
        "aAB",
        [
            ("(aa)+A+", "[1e]"), ("a(aa)*A+", "[1o]"),
            ("(AA)+a+", "[2e]"), ("A(AA)*a+", "[2o]"),
            ("a+", "3"), ("A+", "4"), ("B", "5"),
        ],
        default="6",
    )
    to_upper = "([2o][2e])*[2o]?4"
    to_lower = "([1o][1e])*[1o]?3"
    if exclude_one:
        pattern = f"3(({to_upper}{to_lower})*{to_upper}|({to_upper}{to_lower})+)5"
    else:
        pattern = f"3({to_upper}{to_lower})*({to_upper})?5"
    decider = Decider.from_regex(pattern, observer.output_alphabet)
    return ROSystem(SRS(POWER_RULES), observer, decider, input_alphabet="a")


def test_example_4_1_as_in_paper_accepts_powers_of_two():
    system = powers_of_two_as_in_paper()
    for n in [1, 2, 4, 8, 16]:
        assert system.accepts("a" * n), n
    for n in [0, 3, 6, 9]:
        assert system.accepts("a" * n) is False, n


def test_example_4_1_as_in_paper_also_accepts_other_lengths():
    """Erratum (see README): the decider does not force the phases to alternate, so
    the system accepts every length that is not divisible by 3."""
    system = powers_of_two_as_in_paper()
    result = system.run_on_string("aaaaa")
    assert result.status is Status.ACCEPTED
    assert ["".join(w) for w in result.evolution] == ["aaaaa", "aaaA", "aAA", "aa", "A", "B"]
    assert result.observation == tuple("311345")
    assert [n for n in range(13) if system.accepts("a" * n)] == [1, 2, 4, 5, 7, 8, 10, 11]


def test_example_4_1_corrected_accepts_exactly_powers_of_two():
    system = powers_of_two_corrected()
    accepted = [n for n in range(0, 70) if system.accepts("a" * n)]
    assert accepted == [1, 2, 4, 8, 16, 32, 64]


def test_example_4_1_corrected_as_claimed_in_the_paper():
    system = powers_of_two_corrected(exclude_one=True)
    assert system.srs.is_inverse_context_free()        # same component classes as the paper
    accepted = [n for n in range(0, 70) if system.accepts("a" * n)]
    assert accepted == [2, 4, 8, 16, 32, 64]


# ---------------------------------------------------------------- Example 5.1 (T3)


def test_example_5_1_with_complex_symbols():
    srs = SRS({"a": {"[ca]"}, "b": {"[bd]"}, "[ca]a": {"[ca]"}, "b[bd]": {"[bd]"}, "[ca][bd]": {"Y"}})
    observer = Observer.from_patterns(
        srs.alphabet,
        [("a+b+", "1"), ("[ca]a*b+", "2"), ("[ca]a*b*[bd]", "3"), ("Y", "4")],
        default="5",
    )
    decider = Decider.from_regex("123+4", "12345")
    system = ROSystem(srs, observer, decider, input_alphabet="ab")

    for word in ["ab", "aab", "abbb", "aaabb"]:
        assert system.accepts(word), word
    for word in ["", "a", "b", "ba", "aba", "abab"]:
        assert system.accepts(word) is False, word

    result = system.run_on_string("ab")
    assert result.evolution == (("a", "b"), ("[ca]", "b"), ("[ca]", "[bd]"), ("Y",))
    assert result.observation == ("1", "2", "3", "4")


# ---------------------------------------------------------------- Example 5.2 (T4)


def test_example_5_2_regular_language_decided_by_the_observer():
    srs = SRS({"a": {"c"}, "b": {"c"}})          # every word reaches c^n
    observer = Observer.from_patterns(srs.alphabet, [("a*b", "1")], default="2")
    decider = Decider.from_regex("1{1,2}*", "12")
    system = ROSystem(srs, observer, decider, input_alphabet="ab")
    for word in all_words("ab", 5):
        expected = len(word) > 0 and word[-1] == "b" and "b" not in word[:-1]
        assert system.accepts(word) is expected, word


def test_initial_word_is_observed():
    # O(w0) is the first letter of the observation, even without a rewrite step.
    srs = SRS({"a": {"b"}}, alphabet="abc")
    observer = Observer.from_patterns("abc", [("c", "1")], default="2")
    decider = Decider.from_regex("1", "12")
    system = ROSystem(srs, observer, decider, input_alphabet="abc")
    result = system.run_on_string("c")
    assert result.status is Status.ACCEPTED
    assert result.evolution == (("c",),)
    assert result.observation == ("1",)


# ---------------------------------------------------------------- termination and limits (T5, T6)


def test_cycles_without_irreducible_words_are_rejected_definitely():
    srs = SRS({"a": {"b"}, "b": {"a"}})
    system = ROSystem(srs, trivial_observer("ab"), Decider.from_regex("x*", "x"))
    result = system.run_on_string("aa")
    assert result.status is Status.REJECTED
    assert result.limit_reached is None


def test_cyclic_painter_system_accepts_through_a_cycle():
    srs = SRS({"a": {"b", "c"}, "b": {"a"}})
    observer = Observer.from_patterns("abc", [("{a,b}*", "1"), ("c*", "2")], default="3")
    system = ROSystem(srs, observer, Decider.from_regex("1+2", "123"))
    result = system.run_on_string("b")
    assert result.evolution == (("b",), ("a",), ("c",))
    assert system.accepts("b", max_steps=1) is None    # needs two steps
    assert system.accepts("ab") is False               # a and b cannot turn into c at once


def test_acceptance_only_at_irreducible_words():
    srs = SRS({"a": {"b"}, "b": {"c"}})
    observer = Observer.from_patterns("abc", [("a", "1"), ("b", "2")], default="3")
    # "12" would be accepted, but b is not irreducible: the only evolution is a, b, c.
    assert ROSystem(srs, observer, Decider.from_regex("12", "123")).accepts("a") is False
    assert ROSystem(srs, observer, Decider.from_regex("123", "123")).accepts("a") is True


def test_growing_system_is_undecided_at_the_step_limit():
    system = ROSystem(SRS({"a": {"aa"}}), trivial_observer("a"), Decider.from_regex("x*", "x"))
    result = system.run_on_string("a", max_steps=20)
    assert result.status is Status.UNDECIDED
    assert result.limit_reached == "max_steps"
    assert result.accepted is None


def test_configuration_limit():
    system = ROSystem(SRS({"a": {"aa"}}), trivial_observer("a"), Decider.from_regex("x*", "x"))
    result = system.run_on_string("a", max_configurations=50)
    assert result.status is Status.UNDECIDED
    assert result.limit_reached == "max_configurations"


def test_dead_decider_states_prune_the_search():
    system = ROSystem(SRS({"a": {"aa"}}), trivial_observer("a"), Decider.from_regex("()", "x"))
    # The decider accepts only the empty observation, which never occurs.
    assert system.run_on_string("a").status is Status.REJECTED


# ---------------------------------------------------------------- validation (T7)


def test_input_alphabet_must_be_part_of_sigma():
    srs = SRS({"a": {"b"}})
    with pytest.raises(AlphabetsIncompatibleError):
        ROSystem(srs, trivial_observer("ab"), Decider.from_regex("x*", "x"), input_alphabet="ac")


def test_observer_alphabet_must_equal_sigma():
    srs = SRS({"a": {"b"}})
    with pytest.raises(AlphabetsIncompatibleError, match="only in observer"):
        ROSystem(srs, trivial_observer("abc"), Decider.from_regex("x*", "x"))


def test_output_alphabet_must_equal_decider_alphabet():
    srs = SRS({"a": {"b"}})
    with pytest.raises(AlphabetsIncompatibleError, match="only in decider"):
        ROSystem(srs, trivial_observer("ab"), Decider.from_regex("x*", "xy"))


def test_input_word_must_be_over_input_alphabet():
    srs = SRS({"a": {"b"}})
    system = ROSystem(srs, trivial_observer("ab"), Decider.from_regex("x*", "x"), input_alphabet="a")
    with pytest.raises(AlphabetsIncompatibleError):
        system.run_on_string("ab")


def test_result_string_shows_the_witness():
    text = str(powers_of_two_as_in_paper().run_on_string("aa"))
    assert "accepted" in text
    assert "aa => A => B" in text
