import pytest

from accobs import ConfigStringError, as_word, format_word, make_alphabet, parse_word


@pytest.mark.parametrize(
    "text, expected",
    [
        ("", ()),
        ("abc", ("a", "b", "c")),
        ("aq1q12[ca]b'", ("a", "q1", "q12", "[ca]", "b'")),  # T9
        ("123", ("1", "2", "3")),
        ("q123", ("q123",)),
        ("A''x", ("A''", "x")),
        ("[q0,a]b", ("[q0,a]", "b")),
        (" q1  a ", ("q1", "a")),
        ("äß", ("ä", "ß")),
    ],
)
def test_parse_word(text, expected):
    assert parse_word(text) == expected


@pytest.mark.parametrize("text", ["a-b", "[ca", "ca]", "a_b", "[]", "'a"])
def test_parse_word_rejects_invalid_strings(text):
    with pytest.raises(ConfigStringError):
        parse_word(text)


def test_format_word_inverts_parse():
    for text in ["aq1q12[ca]b'", "abc", "", "1q1[x]"]:
        assert format_word(parse_word(text)) == text


def test_as_word_accepts_strings_tuples_and_lists():
    assert as_word("q1a") == ("q1", "a")
    assert as_word(("q1", "a")) == ("q1", "a")
    assert as_word(["weird symbol"]) == ("weird symbol",)
    with pytest.raises(ConfigStringError):
        as_word(["a", ""])


def test_make_alphabet():
    assert make_alphabet("abq1") == {"a", "b", "q1"}
    assert make_alphabet({"q1", "a"}) == {"q1", "a"}  # not split into characters
