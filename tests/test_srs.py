import pytest

from accobs import SRS, ConfigStringError, RuleError


def test_rules_as_mapping_or_pairs():
    from_mapping = SRS({"a": {"bb", "c"}, "b": {""}})
    from_pairs = SRS([("a", "bb"), ("a", "c"), ("b", "")])
    assert from_mapping.rules == from_pairs.rules
    assert from_mapping.rule_set == {("a",): {("b", "b"), ("c",)}, ("b",): {()}}


def test_alphabet_is_derived_from_both_sides():
    assert SRS({"a": {"bq1"}}).alphabet == {"a", "b", "q1"}


def test_explicit_alphabet_must_contain_rule_symbols():
    assert SRS({"a": {"b"}}, alphabet="abc").alphabet == {"a", "b", "c"}
    with pytest.raises(RuleError):
        SRS({"a": {"b"}}, alphabet="a")


def test_empty_left_hand_side_is_rejected():
    with pytest.raises(RuleError):
        SRS({"": {"a"}})


def test_right_hand_sides_must_be_a_collection():
    with pytest.raises(RuleError):
        SRS({"a": "bc"})


def test_move_one_single_symbol_rules():
    srs = SRS({"a": {"bb", "c"}, "b": {"cc"}})
    assert srs.move_one("abba") == {
        tuple(w)
        for w in ["bbbba", "cbba", "accba", "abcca", "abbbb", "abbc"]
    }


def test_move_one_long_left_hand_sides_and_overlaps():
    srs = SRS({"aa": {"b"}})
    assert srs.move_one("aaa") == {("b", "a"), ("a", "b")}


def test_move_one_matches_symbols_not_characters():  # T9
    srs = SRS({"q1": {"b"}}, alphabet={"q1", "q12", "b"})
    assert srs.move_one(("q12", "q1")) == {("q12", "b")}


def test_move_one_with_deletion_and_complex_symbols():
    srs = SRS({"q1a": {""}})
    assert srs.move_one("bq1ab") == {("b", "b")}


def test_move_one_uses_start_string():
    srs = SRS({"a": {"b"}})
    srs.set_start_string("aa")
    assert srs.move_one() == {("b", "a"), ("a", "b")}


def test_successors_are_sorted():
    srs = SRS({"a": {"c", "b"}})
    assert srs.successors("a") == [("b",), ("c",)]


def test_is_irreducible():
    srs = SRS({"ab": {"c"}})
    assert srs.is_irreducible("ba")
    assert srs.is_irreducible("")
    assert not srs.is_irreducible("cab")


def test_evolutions_example_from_section_2():  # T1
    srs = SRS({"a": {"b", "c"}, "b": {"c"}})
    evolutions = {tuple("".join(w) for w in e) for e in srs.evolutions("ab", max_steps=10)}
    assert evolutions == {
        ("ab", "cb", "cc"),
        ("ab", "ac", "cc"),
        ("ab", "bb", "cb", "cc"),
        ("ab", "bb", "bc", "cc"),
        ("ab", "ac", "bc", "cc"),
    }


def test_evolutions_respect_the_step_bound():
    srs = SRS({"a": {"b", "c"}, "b": {"c"}})
    assert len(list(srs.evolutions("ab", max_steps=2))) == 2
    assert list(SRS({"a": {"b"}}).evolutions("c", max_steps=0)) == [(("c",),)]


@pytest.mark.parametrize(
    "rules, painter, cf, inv_cf, monadic, non_increasing",
    [
        ({"a": {"b", ""}}, True, True, True, False, True),
        ({"a": {""}}, True, True, True, True, True),
        ({"a": {"bb"}}, False, True, False, False, False),
        ({"ab": {"c"}}, False, False, True, True, True),
        ({"ab": {"cd"}}, False, False, False, False, True),
        ({"ab": {"cd"}, "a": {"b"}}, False, False, False, False, True),
        ({"q1q2": {"q3"}}, False, False, True, True, True),  # complex symbols: lengths in symbols
        ({"q1": {"q2"}}, True, True, True, False, True),
    ],
)
def test_classification(rules, painter, cf, inv_cf, monadic, non_increasing):  # T8
    srs = SRS(rules)
    assert srs.is_painter() is painter
    assert srs.is_context_free() is cf
    assert srs.is_inverse_context_free() is inv_cf
    assert srs.is_monadic() is monadic
    assert srs.is_non_increasing() is non_increasing


def test_terminating_symbols():
    assert SRS({"a": {"bc"}}).terminating_symbols() == {"b", "c"}


def test_invalid_words_raise():
    with pytest.raises(ConfigStringError):
        SRS({"a": {"b"}}).move_one("a-b")
