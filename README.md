# accobs

A Python library for simulating **accepting rewriting/observer systems**, as defined in

> M. Cavaliere, P. Leupold: *Observation of String-Rewriting Systems*. Fundamenta Informaticae 74 (2006) 447–462.

An RO system Ω = (Δ, R, O, D) has three components:

- a **string-rewriting system** R, which rewrites the input word;
- an **observer** O, a finite automaton with labelled states, which maps every word of the rewriting sequence to one symbol;
- a **decider** D, a finite automaton that reads the resulting observation.

A word is accepted if some evolution (a rewriting sequence ending in an irreducible word) has an observation that the decider accepts.

## Installation

The library needs Python ≥ 3.10 and has no dependencies.

```bash
pip install -e .            # or just run from the repository root
pip install -e ".[dev]"     # with pytest
```

## Example

Words of length 2ⁿ, after Example 4.1 of the paper:

```python
from accobs import SRS, Observer, Decider, ROSystem

srs = SRS({"aa": {"A"}, "AA": {"a"}, "A": {"B"}, "a": {"B"}})
observer = Observer.from_patterns(
    "aAB",
    [("a+A+", "1"), ("A+a+", "2"), ("a+", "3"), ("A+", "4"), ("B", "5")],
    default="6",
)
decider = Decider.from_regex("3((1*3)|(2*4))*5", "123456")
system = ROSystem(srs, observer, decider, input_alphabet="a")

print(system.run_on_string("aaaa"))
# accepted (6 configurations, depth 4)
#   evolution:   aaaa => Aaa => AA => a => B
#   observation: 3 2 4 3 5
```

**Erratum.** As printed in the paper, Example 4.1 also accepts lengths that are not powers of two: exactly the aⁿ with n not divisible by 3, e.g. `aaaaa ⇒ aaaA ⇒ aAA ⇒ aa ⇒ A ⇒ B` with observation `3 1 1 3 4 5`. The decider does not force the two halving phases to alternate, and a rewrite step in the wrong direction (e.g. `AAAa ⇒ Aaa`) stays in the same observer class.

`examples/paper_examples.py` contains a corrected version with the same rules. Its observer also reports the parity of the number of letters created in the current phase: a forward step flips this parity, a backward step keeps it. The decider then requires the parity to alternate within a phase and the phases to alternate. This system accepts exactly {a^(2ⁿ) : n ≥ 1} (checked up to n = 100).

To run the examples:

```bash
python3 -m examples.paper_examples
```

## Concepts

- **Symbols** are strings such as `a`, `q1`, `A'` or `[ca]`, and **words** are tuples of symbols. Wherever a word is expected you can also write a string, which is split into symbols in this notation:
  - a letter followed by optional digits and optional primes;
  - a single digit;
  - a name in brackets.

  For example, `"aq1[ca]12"` is `("a", "q1", "[ca]", "1", "2")`.
- **`SRS(rules, alphabet=None)`**: the rules are given as a dict from a left-hand side to a set of right-hand sides, or as a list of pairs. The class provides:
  - `move_one` and `successors`, the words reachable in one step;
  - `is_irreducible`;
  - `evolutions`, which enumerates the evolutions;
  - the class tests `is_painter`, `is_context_free`, `is_inverse_context_free`, `is_monadic` and `is_non_increasing`.
- **`Observer(states, alphabet, transitions, output, initial_state)`**: a complete deterministic automaton with labelled states. `Observer.from_patterns(alphabet, [(regex, output), …], default)` builds one from regular expressions; the first one that matches wins.
- **`Decider(states, alphabet, transitions, final_states, initial_state)`**, or `Decider.from_regex(regex, alphabet)`.
- **`ROSystem(srs, observer, decider, input_alphabet=None)`**: the alphabets must fit exactly, as in Definition 4.1. `run_on_string(word, max_steps=1000, max_configurations=1_000_000)` returns a `Result` with:
  - `status`: `ACCEPTED`, `REJECTED` (a definite answer) or `UNDECIDED` (a limit was reached);
  - for accepted words, the witnessing evolution and its observation.

  `accepts(word)` returns `True`, `False` or `None`.

Regular expressions are written over symbols, with these operators:
- concatenation, `|`, `*`, `+`, `?` and `( )`;
- `{a, b}` for any of the listed symbols, and `{^a}` for any symbol except those listed;
- `.` for any symbol of the alphabet.

In general, acceptance by RO systems cannot be decided: Theorem 4.1 of the paper shows they accept all recursively enumerable languages. The simulation is a breadth-first search over pairs (current word, decider state). It is complete up to `max_steps`, and it always ends with a definite answer when only finitely many words are reachable, e.g. for non-increasing (and therefore painter) systems.

## Tests

```bash
python3 -m pytest
```

## License

BSD 3-Clause; see [LICENSE](LICENSE).
