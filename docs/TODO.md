# TODO

Requirement IDs refer to `docs/requirements.md`. Decisions D1–D5 are settled (see §7 there). Status 2026-12-05: phases 0–5 are implemented and the test suite passes; only the commit and the "later" items remain open.

## Phase 0: make the package importable and testable

- [x] Fix the absolute imports in `accobs/base/` so they use `accobs.base…` or relative imports. (R-NF-2)
- [x] Remove the `sys.path` manipulation from the test scripts. (R-NF-2)
- [x] Add a `pyproject.toml` with no runtime dependencies and pytest as a dev dependency. (R-NF-1, R-NF-3)
- [x] Turn the print-only scripts in `tests/` into pytest tests with assertions, named `test_*.py`. (R-NF-3)
- [x] Remove all `print` calls from the library and use `logging` where you need output. (R-RO-12)
- [ ] Commit the pending `readme.md` → `README.md` rename, and untrack the `__pycache__` files (`git rm -r --cached '*.pyc'`).

## Phase 1: symbols and notation (D1)

- [x] Turn `base/config_parser.py` into `accobs/base/notation.py`. (R-SYM-3)
  - `parse_word(str) -> tuple`, with tokens of the form letter + digits + primes, or `[…]`;
  - `format_word(tuple) -> str`;
  - `as_word(x)`, which accepts a str, tuple or list. (R-SYM-2)
- [x] Define the type aliases `Symbol` and `Word`, and a helper that builds alphabets from iterables of symbols. (R-SYM-1, R-SYM-4)
- [x] Write test T9.

## Phase 2: components (rename as part of this, D2)

### `SRS` (`accobs/srs/srs.py`)
- [x] Rename the class to `SRS`. No alias is kept, because the scripts were migrated at the same time. (R-NAME-1)
- [x] Accept rules as a mapping or as (ℓ, r) pairs, with sides in any form R-SYM-2 allows, normalized to tuples. (R-SRS-1)
- [x] Reject rules with an empty left-hand side. (R-SRS-2)
- [x] Derive or validate the alphabet from both sides of the rules and store it in `self.alphabet`. (R-SRS-3)
- [x] Generalize `move_one` to left-hand sides of any length on symbol tuples, including overlapping occurrences. (R-SRS-4)
- [x] Add `is_irreducible`. (R-SRS-5)
- [x] Rewrite `is_painter` and `is_cf` (renamed `is_context_free`) so they check each rule, and add `is_inverse_context_free`, `is_monadic` and `is_non_increasing`. (R-SRS-6)
- [x] Add the bounded enumerator `evolutions(w, max_length)`. (R-SRS-7)
- [x] Fix `terminating_symbols`. (R-SRS-8)

### `Observer` (`accobs/observer/observer.py`)
- [x] Rename the class and the attribute `initial_state`. (R-NAME-1)
- [x] Validate that the observer is complete and deterministic, that σ is total, and that the initial state is valid. (R-OBS-2)
- [x] Add the explicit `output_alphabet` parameter, defaulting to σ(Z). (R-OBS-4)
- [x] Make `run_on_string` accept words in any R-SYM-2 form, and add `observe(sequence)`. (R-OBS-3)

### `Decider` (`accobs/decider/decider.py`)
- [x] Rename the class and the attribute `initial_state`. (R-NAME-1)
- [x] Make `run_on_string` return a `bool`. (R-DEC-2)
- [x] Add `step(state, symbol)` and treat missing transitions as rejection. (R-DEC-1, R-DEC-3)
- [x] Implement `dead_states()` and remove `_find_states_without_exit`, `state_is_life` and `set_state_without_exit`. (R-DEC-4)
- [x] Validate the definition. (R-DEC-5)

### Regular expressions over symbols (needed for tests T2 and T3)
- [x] Write a small parser for patterns over symbols: tokens in the default notation, `( ) | * + ?`, and `{a, b, q1}` classes. It compiles to `re` through the internal single-character mapping. (R-OBS-5, R-SYM-5)
- [x] Add `Observer.from_patterns`, using an ordered list of (pattern, output) pairs plus a default output. (R-OBS-5)
- [x] Add a decider built from a regular expression, via the classical NFA → DFA construction or by wrapping `re`. (R-DEC-6)
  - Note: wrapping `re` gives no states for the online search. The search needs a real DFA, so build the DFA.

## Phase 3: `ROSystem` (`accobs/acceptor/acceptor.py`)

- [x] Rename the class to `ROSystem`. (R-NAME-1)
- [x] Add the input alphabet Δ to the constructor and do the exact interface checks, with messages that name the differing symbols: Δ ⊆ Σ, alphabet(O) = Σ, Ψ(O) = alphabet(D). (R-RO-1, R-RO-2)
- [x] Reject input words that are not over Δ. (R-RO-3)
- [x] Implement the breadth-first search over the pairs (word, decider state): (R-RO-4 to R-RO-9)
  - observe w₀ first;
  - run the decider online;
  - check acceptance only at irreducible words;
  - keep a visited set and parent pointers;
  - prune dead states;
  - enqueue successors in sorted order;
  - respect `max_steps` and `max_configurations`.
- [x] Add the result object with status (`ACCEPTED` / `REJECTED` / `UNDECIDED`), witness evolution, observation and statistics. (R-RO-10)
- [x] Add `accepts()`. (R-RO-11)
- [x] Delete `base/obs_sys_configuration.py`, `base/SRS_string.py`, `base/configqueue.py` and `tests/tests_for_config.py`. (D3)
- [x] Give every exception class an accurate docstring and add `RuleError` and `AutomatonDefinitionError`. (R-ERR-1)
- [x] Re-export the public API from `accobs/__init__.py`. (R-NAME-2)

## Phase 4: tests from the paper

- [x] T1: the R(ab) evolutions.
- [x] T2: Example 4.1 in both versions, with the original decider (n ≥ 0) and the corrected one (n ≥ 1). (Erratum E1)
- [x] T3: Example 5.1, a⁺b⁺, with `[ca]` and `[bd]` as complex symbols.
- [x] T4: Example 5.2, a regular language decided by the observer alone.
- [x] T5: a cyclic non-increasing system gives `REJECTED`.
- [x] T6: a growing system gives `UNDECIDED` at the limit.
- [x] T7: validation errors, including both exact alphabet checks.
- [x] T8: the rule-class predicates, including rules over complex symbols.

## Phase 5: clean-up and documentation

- [x] Replace `accobsTests.py` with `examples/paper_examples.py`. (R-NAME-1)
- [x] Write `README.md` with a short description and a usage example, for instance Example 4.1.
- [x] Fill in `docs/index.md`, or point it to the requirements.
- [x] Update `CLAUDE.md`, including removing the "Known breakage" section once it is fixed.

## Later (out of scope for v1, see requirements §8)

- [ ] Constructions from the proofs: TM → RO (Thm 4.1), InvCF → PA (Cor 4.3), non-in → PA (Thm 5.2), PA → con-PA (Cor 4.2).
- [ ] McNaughton acceptance, to compare with RO acceptance.
- [ ] Restricted observers from Sect. 6: presence of a letter, windows, scattered observation.
- [ ] Visualizing the computation tree.
