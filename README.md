# RSA Security: Two Computational Audits

Two independent research notes on the numbers behind RSA security estimates. Both are
generated end-to-end by the code in this repository — no result in either document is typed
by hand, and no cryptographic library is used to produce any of them.

The shared premise: the constants inside security estimates are usually quoted, rarely
checked. These two notes check some of them, and report the ones that did not survive.

| | Document | Pages | What it asks |
|---|---|---|---|
| 1 | [`rsa2048_research/`](rsa2048_research/) — *RSA-2048 Security Assessment* | 25 | How hard is RSA-2048, really, across factoring, padding oracles, and implementation faults? |
| 2 | [`smoothness_audit/`](smoothness_audit/) — *Where the Heuristics Bend* | 14 | Do the four heuristics that RSA estimates rest on hold up under measurement? |

Neither note attacks RSA. Both are calibration exercises: they establish where the
standard estimates are accurate, where they are conservative, and where a constant is simply
wrong.

---

## 1 · RSA-2048 Security Assessment

`rsa2048_research/RSA-2048_Security_Assessment.pdf`

A full-stack assessment of what "RSA-2048 is secure" means, separating the three things that
are routinely conflated: the hardness of factoring, the security of the padding, and the
correctness of the implementation.

**Headline results**

| Question | Result |
|---|---|
| RSA-2048 factored? | **No.** No public factorization exists; none was produced here. |
| Classical cost (**extrapolated**) | 6.28 × 10¹⁴ core-years calibrated at 829 bits, 2.84 × 10¹⁵ at 768 bits — a 4.5× spread. Not a measurement. |
| Largest verified factorization | RSA-896 (270 digits), factors independently re-verified: p·q = N exactly, both 448-bit probable primes (40 rounds Miller–Rabin, no certificate) |
| Padding oracle | Full Bleichenbacher attack reproduced — plaintext recovered in 31,595 queries. **No key recovery, no factoring.** |
| Implementation attacks | Shared primes 6/6, synthetic entropy-collapse model 48/200, CRT fault, Wiener, Håstad, Coppersmith — all reproduced |
| Quantum | Broken by Shor; current estimates put this under 1M noisy qubits and under a week |

Two arithmetic errors were found by an independent re-run and corrected; both are documented
in Appendix A of the report rather than silently fixed.

## 2 · Where the Heuristics Bend

`smoothness_audit/Heuristics_Audit.pdf`

An audit of four assumptions that RSA security estimates quietly rely on, each converted into
a statement with an explicit constant and then tested against computation.

| # | Finding | Status |
|---|---|---|
| 1 | Sieve values Q(x) are B-smooth at 0.19–0.59 of ρ(u); matched random integers sit at 0.72–0.73. About a factor 2 of the deficit is polynomial-specific. | `[EMPIRICAL]` |
| 2 | Fermat iteration count is exactly k\* = (p+q)/2 − ⌈√n⌉, with E[k\*] = (1+o(1))·√n/(51+36√2), i.e. √n/101.91. | `[THEOREM]` `[PROPOSITION]` |
| 3 | The determinant/LLL calculation predicts the Coppersmith failure boundary to within 2 bits (120.9 / 138.8 / 145.5 predicted vs 121–123 / 139–141 / 145–147 measured). | `[THEOREM]` `[EMPIRICAL]` |
| 4 | Median root-Hermite factor on random dense bases is 1.007–1.011, against the worst-case 2^(1/4) = 1.189. | `[EMPIRICAL]` |

Two results needed revision, both recorded in the failure log (§8.4):

- The smoothness hypothesis was **falsified in its naive form** and replaced with a weaker,
  measured version, after a matched random-integer control showed most of the apparent deficit
  was a finite-size effect.
- The Fermat expectation constant was **wrong by 88%** in the first draft (√n/192 instead of
  √n/101.91). The original proof averaged a numerator and a denominator that are correlated;
  substituting s = √(1+U), t = √(1+V) makes the integrand separable and yields the exact
  constant 51+36√2.

## 3 · RSA, machine-checked

`rsa_formal/`

A Lean 4 / Mathlib formalization of the arithmetic the two notes rest on: RSA correctness (in a
slightly sharper form than the textbook statement, which carries an unused bound), the Fermat
identities, the iteration count `k* = (p+q)/2 − ⌈√n⌉` of §2's finding 2, and the constant
`51 + 36√2`. Thirteen theorems, zero `sorry`, axiom audit clean against Lean's three standard axioms.

It does not formalize security — no formalization can. `rsa_formal/README.md` says exactly what is
and is not claimed.

---

## Reproducing

Each project is self-contained. Both write `results/results.json`, regenerate figures from it,
and build their PDF from the results file — so the prose follows the data.

```bash
# 1 · RSA-2048 assessment  (~90 s)
cd rsa2048_research/code
python3 run_experiments.py     # seeded: MASTER_SEED = 20261201
python3 verify_results.py      # replays each attack from its recorded test vector
python3 make_figures.py
python3 build_report.py --pdf

# 2 · Heuristics audit  (~30 s)
cd ../../smoothness_audit/code
python3 experiments.py
python3 make_figures.py
python3 build_note.py --pdf

# 3 · Formalization  (~3 min cold, Mathlib cache)
cd ../../rsa_formal
lake exe cache get
lake build
lake env lean PrintAxioms.lean
```

**Requirements.** Python 3.11+, `sympy`, `numpy`, `matplotlib`, `fpylll` (lattice reduction),
and Chromium (HTML→PDF only). No cryptographic libraries — every primitive, attack, and
reduction is implemented from scratch in the repository.

## Repository layout

```
rsa2048_research/
  code/          rsa_lib, factorization, attacks, impl_security, experiment and build
                 scripts, plus verify_results.py (replay harness)
  results/       results.json — raw measurements
  figures/       fig1_scaling.png, fig2_benchmarks.png
  RSA-2048_Security_Assessment.pdf
  report.html

smoothness_audit/
  code/          experiments.py, make_figures.py, build_note.py
  results/       results.json — raw measurements
  figures/       fig1_smoothness.png, fig2_coppersmith.png, fig3_lll.png
  Heuristics_Audit.pdf
  note.html

rsa_formal/
  Challenge.lean   trusted statement surface — 13 theorems, `sorry` for proofs
  Solution.lean    the same 13 statements, proved by delegation
  RSAFormal/       the arguments
  Examples.lean    concrete instances, kernel-checked
  PrintAxioms.lean the axiom audit
```

## Scope

Nothing here is a claim about the security of any deployed system. Both notes audit the
constants inside estimates that other documents make; where they find an error, it is a
constant-factor error, and constant factors do not move a twelve-order-of-magnitude security
margin. They do move parameter tables, sieve-yield estimates, and the practical boundaries of
partial-key attacks — which is where practitioners actually live.

All experiments run on toy-to-medium parameters (512–1024 bit moduli for the attacks,
8–32 bit primes for the counting experiments). No result here should be read as an estimate
of the cost of a real attack at cryptographic scale.
