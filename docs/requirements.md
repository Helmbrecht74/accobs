# Requirements: accobs – simulating rewriting/observer systems

## 1. Purpose and source

`accobs` is a Python library for simulating the **rewriting/observer systems (RO systems)**, also called accepting observer systems, that are defined in:

> M. Cavaliere, P. Leupold: *Observation of String-Rewriting Systems*. Fundamenta Informaticae 74 (2006) 447–462. The paper is in `material/FIversion.pdf`.

The library builds such a system from its three components (string-rewriting system, observer and decider) and decides, as far as that is possible, whether a given input word is accepted. The existing code fragment (`srs`, `observer`, `decider`, `acceptor` and `base/`) already follows this architecture. These requirements keep that architecture and say how to complete and correct it.

Keywords: **MUST** marks a requirement for the first complete version. **SHOULD** marks one that is strongly desired. **MAY** marks an optional one.

## 2. The formal model (summary of the paper)

| Concept | Paper | Notes |
|---|---|---|
| String-rewriting system | R ⊆ Σ\* × Σ\*, rules ℓ → r | Rules with ℓ = λ are excluded (Sect. 2). |
| One step | u ⇒ v iff u = w₁ℓw₂, v = w₁rw₂ for some (ℓ, r) ∈ R | |
| Irreducible | w contains no factor from Dom(R); the set of these is IRR(R) | |
| Evolution | ⟨w₀, …, wₙ⟩ with w₀ ⇒ … ⇒ wₙ and **wₙ irreducible**; R(w) is the set of evolutions starting at w | n = 0 is allowed if w is irreducible. |
| Observer | monadic transducer O = (Z, Σ, Ψ, z₀, δ, σ): a **complete, deterministic** FA whose states carry labels σ: Z → Ψ | O(w) = σ(δ\*(z₀, w)); O(w₁, …, wₙ) = O(w₁)⋯O(wₙ) |
| Decider | finite automaton D with input alphabet Ψ | D(x) ∈ {yes, no} |
| RO system | Ω = (Δ, R, O, D), with input alphabet Δ ⊆ Σ | |
| Language | L(Ω) = { w ∈ Δ\* : ∃ s ∈ R(w) with D(O(s)) = yes } | |

Consequences for the implementation:

- **The initial word is observed.** The observation of ⟨w₀, …, wₙ⟩ has n + 1 letters, and O(w₀) is the first one. Example 5.2 of the paper depends on this.
- **A word is accepted only at the end of a complete evolution**, i.e. when an irreducible string is reached. Prefixes of evolutions are never accepted.
- **Rewriting is nondeterministic.** A word is accepted if *some* evolution is accepted, so the simulation is a search through the tree of computations.
- **Acceptance cannot be decided in general.** By Theorem 4.1, RO(CF, MT, FA) = RE. The library can therefore only offer a semi-decision procedure with resource limits, and it must report honestly when a limit cut the search short.
- **Some classes can be decided.** For non-increasing systems (|ℓ| ≥ |r|; this includes painter, inverse context-free and monadic systems) only finitely many strings are reachable from w. With the search state of R-RO-6 the search then always terminates with a definite answer, which matches RO(non-in, MT, FA) = CS.

## 3. Mapping between the paper and the code

| Paper | Code (current) | Code (target) |
|---|---|---|
| symbol, word | one character, `str` | `Symbol` = `str` such as `a` or `q1`; `Word` = `tuple[Symbol, ...]` (R-SYM) |
| R | `accobs.srs.srs.srs` | `accobs.srs.srs.SRS` |
| O (monadic transducer) | `accobs.observer.observer.observer` | `accobs.observer.observer.Observer` |
| D (decider) | `accobs.decider.decider.decider` | `accobs.decider.decider.Decider` |
| Ω (RO system) | `accobs.acceptor.acceptor.acceptor` | `accobs.acceptor.acceptor.ROSystem` |
| configuration during the search | `base.obs_sys_configuration.Obs_Sys_Configuration` | internal pair (word, decider state), see R-RO-6 |
| order of configurations | `base.configqueue.ConfigQueue`, `base.SRS_string.SRS_String` | dropped; a FIFO queue gives breadth-first order (R-RO-7) |
| notation for configurations | `base.config_parser.ConfigurationParser` | `accobs.base.notation`: parses and prints words made of complex symbols (R-SYM-3) |

- **R-NAME-1 (MUST).** The classes are renamed as in the table, and the attribute `intial_state` becomes `initial_state`. Since `accobsTests.py` was migrated (to `examples/paper_examples.py`) together with the rename, the old lowercase names are not kept as aliases.
- **R-NAME-2 (SHOULD).** `accobs/__init__.py` re-exports `SRS`, `Observer`, `Decider`, `ROSystem`, the notation helpers and the exceptions, so that `from accobs import ROSystem` works.

## 4. Functional requirements

### 4.1 Symbols, words and notation

The paper's constructions need symbols that are not single characters: pairs in Φ × Q (written qₐ⁰ in the paper), primed copies such as A′, compound letters such as [ca], and states such as q1.

- **R-SYM-1 (MUST).** A **symbol** is a non-empty `str`, for example `a`, `q1`, `A'` or `[ca]`. A **word** is a `tuple` of symbols, and λ is `()`. Inside the library, words are always tuples, and the SRS, the observer and the decider all use this one representation.
- **R-SYM-2 (MUST).** Every public method that takes a word also accepts:
  - a tuple or list of symbols, used as given;
  - a `str`, which is parsed with the default notation (R-SYM-3).

  Methods that return words return tuples.
- **R-SYM-3 (MUST).** The default notation is the one `config_parser.py` started with. A word written as a string is a concatenation of tokens, where each token is one of:
  - a letter followed by optional digits and optional primes (regex `[^\W\d_][0-9]*'*`), for example `a`, `q1`, `q12'`;
  - a single digit followed by optional primes, so `123` is three symbols while `q123` is one. This lets the paper's observation symbols 1, 2, 3, … be written as they are, for example in the decider `123+4`;
  - a bracketed name `[…]` without nested brackets, for example `[ca]` or `[q0,a]`.

  Tokens are self-delimiting, so concatenating them is unambiguous. For example, `aq1q12[ca]b'` is (`a`, `q1`, `q12`, `[ca]`, `b'`). Any other character raises `ConfigStringError`, which already exists. `format_word(word)` is the inverse and joins the symbols. A symbol that does not fit the notation can still be used inside a tuple, but it cannot be parsed from a string.
- **R-SYM-4 (MUST).** Every alphabet is a `frozenset` of symbols. Alphabets given as iterables of strings are not split into characters: `{'q1', 'a'}` is a two-symbol alphabet.
- **R-SYM-5 (MAY).** For speed, the implementation MAY map symbols to private single characters internally, for example in order to use `str.find` or `re`. This must not be visible in the API.

### 4.2 String-rewriting system (`SRS`)

- **R-SRS-1 (MUST).** The constructor takes the rules as a mapping from a left-hand side to a set of right-hand sides, as the current code does, or as an iterable of (ℓ, r) pairs. Both sides are words in any form R-SYM-2 allows, for example `{'q1a': {'bq2', ''}}`.
- **R-SRS-2 (MUST).** Rules with an empty left-hand side MUST be rejected with an `AccobsError` subclass. Empty right-hand sides (deleting rules) MUST be allowed.
- **R-SRS-3 (MUST).** The alphabet Σ can be given explicitly or derived. If it is derived, it is the set of all symbols occurring on either side of any rule. Today only the left-hand sides are used, and the value is never stored. An explicit alphabet MUST contain every symbol used in the rules. The alphabet MUST be available as the attribute `alphabet`.
- **R-SRS-4 (MUST).** `move_one(w)` returns the set of all v with w ⇒ v. It MUST support left-hand sides **of any length** and every occurrence, including overlapping ones. Matching is on symbols, not characters: the rule `q1 → b` does not apply inside `q12`.
- **R-SRS-5 (MUST).** `is_irreducible(w)` reports whether w ∈ IRR(R).
- **R-SRS-6 (MUST).** Predicates for the rule classes used in the paper, implemented over individual rules, with lengths counted in symbols:
  - `is_painter`: |ℓ| = 1 and |r| ≤ 1
  - `is_context_free`: |ℓ| ≤ 1
  - `is_inverse_context_free`: |r| ≤ 1
  - `is_monadic`: inverse context-free and |ℓ| > |r|
  - `is_non_increasing`: |ℓ| ≥ |r|
- **R-SRS-7 (SHOULD).** `evolutions(w, max_steps)` enumerates R(w) in a deterministic order, cut off at evolutions of more than `max_steps` rewrite steps. It is used for tests and for exploration; see test T1.
- **R-SRS-8 (MAY).** `terminating_symbols()` returns Σ \ Dom(R), and is meaningful for painter and CF systems only.
- **R-SRS-9 (MAY).** The stateful `set_start_string` / `current_string` API MAY stay for convenience, but the library itself MUST NOT depend on it.

### 4.3 Observer (`Observer`, a monadic transducer)

- **R-OBS-1 (MUST).** The constructor is `(states, alphabet, transitions, output, initial_state, output_alphabet=None)`, with `transitions[state][symbol] -> state` and `output[state] -> Ψ-symbol`. States are hashable values. Input and output symbols follow R-SYM, so an output may be a complex symbol such as `T1` or `Tf`, as in the proof of Thm 4.1.
- **R-OBS-2 (MUST).** On construction the observer MUST check that:
  - δ is **complete** (defined for every state and every symbol of the alphabet) and deterministic;
  - every target is a state;
  - σ is defined for every state;
  - the initial state is a state.

  Any violation raises a descriptive `AccobsError` subclass.
- **R-OBS-3 (MUST).** `run_on_string(w)` returns O(w) as a single symbol. The output alphabet Ψ is the attribute `output_alphabet` (formerly a method). `observe(sequence)` returns the observation O(w₁, …, wₙ) as a word.
- **R-OBS-4 (MUST).** The output alphabet Ψ can be given explicitly and defaults to σ(Z). An explicit Ψ must contain σ(Z). Because the interface check is exact (R-RO-2), Ψ must be explicit if the decider's alphabet contains symbols that the observer never outputs.
- **R-OBS-5 (SHOULD).** There SHOULD be a convenience constructor, `Observer.from_patterns`, for observers defined like the observers in the paper: an ordered list of (pattern, output) pairs plus a default output, where the first full match wins. This makes the paper's examples testable without building DFAs by hand.
  - Patterns are regular expressions **over symbols**, written in the default notation (R-SYM-3) with the operators `( ) | * + ?` and symbol classes `{a, b, q1}`. Example 4.1 then reads `a+A+`, `A+a+`, …
  - Implementation: every pattern is compiled to a complete DFA (`accobs.base.regex`), and the observer is the product of these DFAs. The result is therefore a genuine monadic transducer.
  - The alphabet must be given explicitly, because completeness cannot be derived from the patterns.

### 4.4 Decider (`Decider`)

- **R-DEC-1 (MUST).** The constructor is `(states, alphabet, transitions, final_states, initial_state)`. It is a deterministic FA over Ψ, with symbols following R-SYM. Transitions MAY be partial, and a missing transition means rejection (an implicit dead state).
- **R-DEC-2 (MUST).** `run_on_string(x)` returns a `bool` meaning yes/no. Today it returns the final state and prints every step.
- **R-DEC-3 (MUST).** `step(state, symbol)` returns the successor state, or `None` if the transition is undefined. The search needs it to run the decider online.
- **R-DEC-4 (MUST).** `dead_states()` returns the states from which no final state can be reached. The search uses it for pruning. This replaces `_find_states_without_exit`, `state_is_life` and `set_state_without_exit`.
- **R-DEC-5 (MUST).** The decider validates its definition: transition targets are states, final states and the initial state are states, and transition symbols are in the alphabet.
- **R-DEC-6 (SHOULD).** There SHOULD be a convenience constructor that builds a decider from a regular expression over symbols, in the same syntax as R-OBS-5. The paper always gives deciders as regular expressions, for example 3((1\*3) ∪ (2\*4))\*5.

### 4.5 RO system (`ROSystem`): construction

- **R-RO-1 (MUST).** `ROSystem(srs, observer, decider, input_alphabet=None)` represents Ω = (Δ, R, O, D). Δ defaults to Σ.
- **R-RO-2 (MUST).** The constructor checks the interfaces **exactly** as in Definition 4.1 and raises `AlphabetsIncompatibleError` with a message that names the missing or extra symbols if any check fails:
  - Δ ⊆ Σ;
  - alphabet(O) = Σ;
  - Ψ(O) = alphabet(D).
- **R-RO-3 (MUST).** An input word containing a symbol outside Δ raises an error.

### 4.6 RO system: acceptance

- **R-RO-4 (MUST).** `run_on_string(w, max_steps=…, max_configurations=…)` searches for an evolution s ∈ R(w) with D(O(s)) = yes.
- **R-RO-5 (MUST).** The observation of every evolution starts with O(w₀). Acceptance is checked **only at irreducible words**.
- **R-RO-6 (MUST).** The search state is the pair **(current word, current decider state)**, and the decider reads the observations online, as in the proof of Corollary 4.1. Two partial evolutions that reach the same pair can be swapped for each other, so each pair needs to be explored only once.
  - This replaces the current configuration (SRS string, full observation string). That configuration can never repeat on a cycle such as a → b → a, because the observation keeps growing, so the visited set does not stop the search.
  - The pair is an internal frozen dataclass or tuple, so no public configuration class is needed.
- **R-RO-7 (MUST).** The exploration is breadth-first by evolution length, using a FIFO queue (`collections.deque`), so it is **complete**: every accepting evolution of length ≤ `max_steps` is found. For reproducibility, the successors of each word are enqueued in a fixed order, for example sorted.
- **R-RO-8 (MUST).** Pairs whose decider state is dead (R-DEC-4) or whose transition is undefined are pruned.
- **R-RO-9 (MUST).** The search stops at the first accepting configuration, or when no configurations are left, or when a limit is reached.
- **R-RO-10 (MUST).** The result is an object with these fields:
  - `status`: `ACCEPTED`, `REJECTED` (the search covered everything, so the answer is definite) or `UNDECIDED` (a limit was reached first);
  - `evolution`: for `ACCEPTED`, the witnessing evolution ⟨w₀, …, wₙ⟩, rebuilt from parent pointers;
  - `observation`: the observation O(w₀, …, wₙ) of that evolution;
  - statistics: configurations explored, maximum depth reached, and which limit was hit.
- **R-RO-11 (SHOULD).** `accepts(w, …)` returns `True`, `False` or `None` (undecided).
- **R-RO-12 (MUST).** The library MUST NOT write to stdout. Diagnostic output goes through `logging`.

### 4.7 Errors

- **R-ERR-1 (MUST).** All errors raised by the library are subclasses of `AccobsError`: `AlphabetsIncompatibleError`, `StateFormatError`, `ConfigStringError`, and new ones as needed, for example `RuleError` and `AutomatonDefinitionError`. Exception classes get accurate docstrings.

## 5. Non-functional requirements

- **R-NF-1.** Python ≥ 3.10, with no runtime dependencies.
- **R-NF-2.** The package can be imported as `accobs` from the repository root and after `pip install -e .`. Imports inside the package use the package name (`accobs.base…`) or are relative. No test or script manipulates `sys.path`.
- **R-NF-3.** The project has a `pyproject.toml`. Tests are pytest tests with assertions, named `tests/test_*.py`.
- **R-NF-4.** Public classes and functions have type hints and docstrings. The docstrings use the paper's notation.
- **R-NF-5.** Results are deterministic: the same input gives the same witness and the same statistics.

## 6. Acceptance tests derived from the paper

| ID | Source | What is checked |
|---|---|---|
| T1 | Sect. 2, R = {(a,b), (a,c), (b,c)} | `evolutions("ab")` returns exactly the 5 evolutions listed in the paper. |
| T2 | Example 4.1, a^(2ⁿ) | The system as printed (rules {(aa,A), (AA,a), (A,B), (a,B)}, the 6-class observer, the decider 3((1\*3) ∪ (2\*4))\*5) accepts all powers of two, but also every aⁿ with n not divisible by 3; see erratum E1. The corrected system accepts exactly {a^(2ⁿ) : n ≥ 0} (checked up to n = 69). |
| T3 | Example 5.1 | R′ = {(a,[ca]), (b,[bd]), ([ca]a,[ca]), (b[bd],[bd]), ([ca][bd],Y)} with its observer and the decider 123⁺4 accepts ab, aab and abbb, and rejects λ, a, b, ba and aba. This also exercises the bracketed complex symbols. |
| T4 | Example 5.2 | An observer that tests membership in a regular L, with the decider 1{1,2}\*, accepts exactly L, provided the SRS has an evolution for every word. |
| T5 | termination | For R = {(a,b), (b,a)} (non-increasing, no irreducible word is reachable) the result is `REJECTED`, not `UNDECIDED`. A painter system with cycles terminates. |
| T6 | limits | For R = {(a,aa)} the result is `UNDECIDED` once a limit is reached. |
| T7 | validation | Each of these raises the documented error: an observer alphabet different from Σ, a Ψ different from the decider's alphabet, an incomplete observer, a rule with an empty left-hand side, an input symbol outside Δ. |
| T8 | classification | The predicates of R-SRS-6 give the right answers on sample systems, including rules over complex symbols, where lengths are counted in symbols. |
| T9 | notation | `aq1q12[ca]b'` parses to (`a`, `q1`, `q12`, `[ca]`, `b'`), `format_word` inverts the parse, and invalid strings raise `ConfigStringError`. The rule `q1 → b` does not rewrite inside `q12`. |

## 7. Decisions and errata

Decisions taken on 2026-12-05:

| | Decision |
|---|---|
| D1 | Complex symbols such as `q1` are supported. Words are tuples of symbols, and strings are parsed with the default notation (R-SYM). `config_parser.py` is kept and extended as `accobs.base.notation`. |
| D2 | The classes are renamed to PEP 8 names (R-NAME-1). |
| D3 | `Obs_Sys_Configuration`, `SRS_String` and `ConfigQueue` are dropped: the search needs neither a public configuration class nor a priority queue (R-RO-6, R-RO-7). |
| D4 | The interface checks are exact, as in Definition 4.1 (R-RO-2). |
| D5 | Example 4.1 is wrong in the paper; see E1. The tests cover the printed version and a corrected one. |

Errata in the paper:

- **E1 (Example 4.1).** The system as printed accepts more than {a^(2ⁿ) : n ≥ 1}. The simulation found that it accepts exactly the aⁿ with n not divisible by 3.
  - **n = 0.** `a` is accepted with the observation O(a) O(B) = 3 5.
  - **Phases mixed.** The decider allows 1\*3 directly after 3 and does not force the phase a → A (2\*4) to alternate with the phase A → a (1\*3). Example: `aaaaa ⇒ aaaA ⇒ aAA ⇒ aa ⇒ A ⇒ B`, observation 3 1 1 3 4 5.
  - **Backward steps.** Even with the decider 3(2\*4 1\*3)\*(2\*4)?5, a step in the wrong direction stays in the same shape class, for example `AAAa ⇒ Aaa` (both A⁺a⁺). The only invariant left is the weight #a + 2#A, which a backward step lowers by 3. That is why exactly the lengths divisible by 3 are rejected.
  - **Correction.** A forward step flips the parity of the number of newly created letters, and a backward step keeps it. The corrected observer reports this parity: classes [1e]/[1o] for a⁺A⁺ with an even/odd number of a, and [2e]/[2o] for A⁺a⁺ with an even/odd number of A. The decider is 3(P₂P₁)\*P₂?5 with P₂ = ([2o][2e])\*[2o]?4 and P₁ = ([1o][1e])\*[1o]?3. This accepts exactly {a^(2ⁿ) : n ≥ 0}. With the decider 3((P₂P₁)\*P₂ ∪ (P₂P₁)⁺)5, which demands at least one halving phase, it accepts exactly {a^(2ⁿ) : n ≥ 1}, the language the paper claims (checked up to n = 100). See `tests/test_rosystem.py` and `examples/paper_examples.py`.

## 8. Out of scope for the first version (possible extensions)

- The constructions from the proofs as library functions:
  - a Turing machine → an RO(CF, MT, FA) system (Thm 4.1);
  - InvCF → PA (Cor 4.3);
  - non-in → PA (Thm 5.2);
  - PA → con-PA (Cor 4.2).
- Acceptance as McNaughton languages (t₁wt₂ ⇒\* Y), to compare with RO acceptance.
- Checking confluence, for example with critical pairs for terminating systems.
- Nondeterministic deciders.
- Restricted observers from Sect. 6:
  - observers that only test for the presence of a letter;
  - window observers that read a prefix or factor of fixed length;
  - observers that see only a scattered subword of the evolution.
- Visualizing the computation tree.
