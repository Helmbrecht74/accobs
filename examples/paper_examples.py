"""
Examples 4.1 and 5.1 of Cavaliere & Leupold, "Observation of
String-Rewriting Systems". Run from the repository root with

    python3 -m examples.paper_examples
"""

from accobs import SRS, Decider, Observer, ROSystem


def example_4_1(corrected: bool, exclude_one: bool = False) -> ROSystem:
    """Words a^(2^n). The version in the paper also accepts other lengths
    (every n not divisible by 3, because backward steps such as
    AAAa => Aaa go unnoticed; see the erratum in the README); the corrected observer also
    reports the parity of the number of newly created letters, so that the
    decider can forbid backward steps. With ``exclude_one`` the decider also
    demands at least one halving phase, so that exactly {a^(2^n) : n >= 1}
    is accepted, as claimed in the paper."""
    srs = SRS({"aa": {"A"}, "AA": {"a"}, "A": {"B"}, "a": {"B"}})
    if not corrected:
        observer = Observer.from_patterns(
            "aAB", [("a+A+", "1"), ("A+a+", "2"), ("a+", "3"), ("A+", "4"), ("B", "5")], default="6"
        )
        decider = Decider.from_regex("3((1*3)|(2*4))*5", "123456")
    else:
        observer = Observer.from_patterns(
            "aAB",
            [
                ("(aa)+A+", "[1e]"), ("a(aa)*A+", "[1o]"),
                ("(AA)+a+", "[2e]"), ("A(AA)*a+", "[2o]"),
                ("a+", "3"), ("A+", "4"), ("B", "5"),
            ],
            default="6",
        )
        to_upper, to_lower = "([2o][2e])*[2o]?4", "([1o][1e])*[1o]?3"
        if exclude_one:
            pattern = f"3(({to_upper}{to_lower})*{to_upper}|({to_upper}{to_lower})+)5"
        else:
            pattern = f"3({to_upper}{to_lower})*({to_upper})?5"
        decider = Decider.from_regex(pattern, observer.output_alphabet)
    return ROSystem(srs, observer, decider, input_alphabet="a")


def example_5_1() -> ROSystem:
    """The language a+b+, with the compound symbols [ca] and [bd]."""
    srs = SRS({"a": {"[ca]"}, "b": {"[bd]"}, "[ca]a": {"[ca]"}, "b[bd]": {"[bd]"}, "[ca][bd]": {"Y"}})
    observer = Observer.from_patterns(
        srs.alphabet,
        [("a+b+", "1"), ("[ca]a*b+", "2"), ("[ca]a*b*[bd]", "3"), ("Y", "4")],
        default="5",
    )
    return ROSystem(srs, observer, Decider.from_regex("123+4", "12345"), input_alphabet="ab")


def main() -> None:
    variants = [
        ("as in the paper", example_4_1(False)),
        ("corrected, n >= 0", example_4_1(True)),
        ("corrected, n >= 1", example_4_1(True, exclude_one=True)),
    ]
    for name, system in variants:
        accepted = [n for n in range(40) if system.accepts("a" * n)]
        print(f"Example 4.1 ({name}): a^n accepted for n in {accepted}")
    print("\nWitness for a^8 (corrected):", example_4_1(True).run_on_string("a" * 8), sep="\n")

    system = example_5_1()
    print("\nExample 5.1:")
    for word in ["ab", "aabbb", "ba", "aba"]:
        print(f"  {word!r}: {system.run_on_string(word)}")


if __name__ == "__main__":
    main()
