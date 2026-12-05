import pytest

from accobs import AutomatonDefinitionError, Decider, Observer

STATES = {"q1", "q2"}
TRANSITIONS = {"q1": {"a": "q1", "b": "q2"}, "q2": {"a": "q2", "b": "q2"}}


def make_observer(**changes):
    arguments = dict(
        states=STATES, alphabet="ab", transitions=TRANSITIONS,
        output={"q1": "x", "q2": "y"}, initial_state="q1",
    )
    arguments.update(changes)
    return Observer(**arguments)


# ---------------------------------------------------------------- observer


def test_observer_output():
    observer = make_observer()
    assert observer.run_on_string("aaaaa") == "x"
    assert observer.run_on_string("aababbaa") == "y"
    assert observer.run_on_string("") == "x"
    assert observer.observe(["a", "ab", "b"]) == ("x", "y", "y")
    assert observer.output_alphabet == {"x", "y"}


def test_observer_explicit_output_alphabet():
    assert make_observer(output_alphabet="xyz").output_alphabet == {"x", "y", "z"}
    with pytest.raises(AutomatonDefinitionError):
        make_observer(output_alphabet="x")


@pytest.mark.parametrize(
    "changes",
    [
        {"transitions": {"q1": {"a": "q1"}, "q2": {"a": "q2", "b": "q2"}}},   # incomplete
        {"transitions": {**TRANSITIONS, "q1": {"a": "q3", "b": "q2"}}},        # unknown target
        {"transitions": {**TRANSITIONS, "q1": {"a": "q1", "b": "q2", "c": "q1"}}},  # foreign symbol
        {"output": {"q1": "x"}},                                              # sigma not total
        {"initial_state": "q0"},
    ],
)
def test_observer_validation(changes):
    with pytest.raises(AutomatonDefinitionError):
        make_observer(**changes)


def test_observer_from_patterns_first_match_wins():
    observer = Observer.from_patterns("abq1", [("a+", "1"), ("a*b", "2"), (".*q1", "3")], default="0")
    assert observer.run_on_string("aa") == "1"
    assert observer.run_on_string("b") == "2"
    assert observer.run_on_string("abq1") == "3"
    assert observer.run_on_string("") == "0"
    assert observer.output_alphabet == {"0", "1", "2", "3"}


# ---------------------------------------------------------------- decider


def make_decider():
    return Decider(STATES, "ab", TRANSITIONS, {"q2"}, "q1")


def test_decider_returns_bool():
    decider = make_decider()
    assert decider.run_on_string("aab") is True
    assert decider.run_on_string("aaa") is False


def test_decider_partial_transitions_reject():
    decider = Decider({0, 1}, "ab", {0: {"a": 1}}, {1}, 0)
    assert decider.run_on_string("a")
    assert not decider.run_on_string("b")
    assert decider.step(0, "b") is None
    assert decider.is_dead(None)


def test_dead_states():
    decider = Decider({0, 1, 2}, "ab", {0: {"a": 1, "b": 2}, 2: {"a": 2}}, {1}, 0)
    assert decider.dead_states() == {2}
    assert make_decider().dead_states() == set()


@pytest.mark.parametrize(
    "arguments",
    [
        ({0}, "a", {0: {"a": 1}}, {0}, 0),   # unknown target
        ({0}, "a", {0: {"b": 0}}, {0}, 0),   # foreign symbol
        ({0}, "a", {}, {1}, 0),              # unknown final state
        ({0}, "a", {}, {0}, 1),              # unknown initial state
    ],
)
def test_decider_validation(arguments):
    with pytest.raises(AutomatonDefinitionError):
        Decider(*arguments)


def test_decider_from_regex():
    decider = Decider.from_regex("123+4", "12345")
    assert decider.run_on_string("1234")
    assert decider.run_on_string("123334")
    assert not decider.run_on_string("124")
