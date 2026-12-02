# RSA, machine-checked

A Lean 4 / Mathlib formalization of the mathematical claims in
[`../rsa2048_research`](../rsa2048_research) and [`../smoothness_audit`](../smoothness_audit).

Built in the style of [`anthropics/formal-math`](https://github.com/anthropics/formal-math):
a small trusted statement file (`Challenge.lean`), a proof file (`Solution.lean`), and an
axiom audit that prints what each theorem actually rests on.

---

## What this does, and what it does not

**It does not solve RSA.** No formalization does, and none can. Factoring a 2048-bit modulus and
proving that factoring is hard are open problems about *the absence of algorithms*. Lean checks
proofs of formulas; "there is no efficient algorithm" is not a formula that a proof assistant can
settle by computation.

**It does something narrower and useful:** it converts the report's *correctness* claims — the
ones that are true by arithmetic — from prose into kernel-checked theorems. Where the report says
"decryption inverts encryption", the claim now has a proof term.

---

## Theorems

| Theorem | Statement | Status |
|---|---|---|
| `rsa_correct` | `(m^e)^d ≡ m (mod pq)` when `ed ≡ 1 (mod (p−1)(q−1))` and `m < pq` | **Proved** |
| `rsa_correct_unbounded` | The same without `m < pq` — the bound is redundant | **Proved** |
| `fermat_sq_identity` | `(p+q)² − 4pq = (q−p)²` over `ℤ` | **Proved** |
| `fermat_gap` | `(p+q)/2 − √(pq) = (√q − √p)²/2` over `ℝ` | **Proved** |
| `fermat_witness` | For odd `p ≤ q`, `((p+q)/2)² − pq` is a perfect square | **Proved** |
| `fermat_witness_classification` | If `s² − pq` is a square then `s = (p+q)/2` or `s = (pq+1)/2` | **Proved** |
| `fermat_minimal` | Every Fermat witness satisfies `s ≥ (p+q)/2` | **Proved** |
| `prime_mul_not_square` | A product of two distinct primes is not a perfect square | **Proved** |
| `fermat_scan_start` | `⌈√n⌉`, written `Nat.sqrt n + 1`, is the least `s` with `n < s²` | **Proved** |
| `fermat_sqrt_le_mid` | For odd distinct `p, q`: `⌈√n⌉ ≤ (p+q)/2` | **Proved** |
| `fermat_iteration_count` | The scan first succeeds at `(p+q)/2`, i.e. after `k* = (p+q)/2 − ⌈√n⌉` steps | **Proved** |
| `fermat_steps_eq_floor` | `k* = ⌊(√q − √p)²/2⌋` — the ceiling drops out | **Proved** |
| `fermat_zero_steps_iff` | `k* = 0` iff `(q−p)² < 4(p+q−1)` | **Proved** |
| `fermat_constant_value` | `(4/3)(2√2−1)(√2−1) − 1 = (17−12√2)/3` | **Proved** |
| `fermat_constant_reciprocal` | `1 / ((17−12√2)/3) = 51 + 36√2` | **Proved** |

Fifteen theorems, fifteen proofs, zero `sorry` in `Solution.lean`.

### The cost law

`fermat_steps_eq_floor` is the useful form of the iteration count. Because `(p+q)/2` is an
integer and `⌊m − x⌋ = m − ⌈x⌉`, the ceiling disappears:

  `k* = ⌊(√q − √p)² / 2⌋ = ⌊(q−p)² / (2(p+q+2√n))⌋`.

That is what makes the expectation computable: `E[k*] = E[(√q−√p)²]/2 + O(1)`, a second
moment rather than an integral over a density. The companion `fermat_zero_steps_iff` reads
the same identity at `k* = 0`: Fermat succeeds on the first trial exactly when
`|q−p| < 2√(p+q)`, i.e. when the primes agree to within about half their bit length.

### The one sharpening

The textbook statement of RSA correctness carries `m < n`. The proof never uses it: it is a
congruence argument modulo `p` and modulo `q` separately, and the Chinese remainder theorem does
not care about magnitude. `rsa_correct_unbounded` states this, and `rsa_correct` derives the
bounded form from it. This is small, but it is the kind of thing a formalization finds that a
prose proof glosses over.

---

## What is *not* formalized

This matters more than the table above, so it is stated plainly.

**1. RSA security.** Nothing here says recovering `m` is hard. The theorems are about the
correctness of the primitive, not its strength. A proof that RSA is secure would be a proof that
`P ≠ NP`-adjacent statements hold, which is open.

**2. The Fermat iteration count — now proved.** The report's Theorem 2
states `k* = (p+q)/2 − ⌈√n⌉` exactly. This is now a theorem, not a simulation:
`fermat_witness_classification` shows the only witnesses are the midpoint and the trivial
`(pq+1)/2`, `fermat_minimal` turns that into `s ≥ (p+q)/2`, and `fermat_iteration_count` says the
first `s ≥ ⌈√n⌉` that works is the midpoint, after exactly `k*` steps. Two small modelling choices
are worth naming: `⌈√n⌉` is written `Nat.sqrt n + 1`, which is legitimate because `pq` with `p ≠ q`
is not a perfect square (`prime_mul_not_square`), so ceiling and floor-plus-one coincide; and
`fermat_scan_start` pins that number as the least `s` with `n < s²`. The theorem counts *steps of
the scan*, not arithmetic operations. The step count is exact; the cost of a step is not
modelled.

**3. The Fermat expectation.** The report's Proposition 3 states
`E[k*] = (1+o(1))·√n/(51+36√2)`. What is formalized here is only the algebraic identity at the
end of the derivation: that `(4/3)(2√2−1)(√2−1) − 1` equals `(17−12√2)/3`. The *expectation*
itself — the integral over `[1, √2]` with density `2s`, and the claim that the model matches
uniformly random primes — is **not** formalized. This is the honest boundary: the arithmetic
step is now certain, the probabilistic step is still an argument on paper.

**4. Everything about the attacks.** Wiener, Håstad, Bleichenbacher, Coppersmith, the CRT fault.
Their *correctness as algorithms* is executable and was already checked by replay
(`../rsa2048_research/code/verify_results.py`). Formalizing their *bounds* is a much larger
project — Wiener's theorem needs continued-fraction theory, Coppersmith needs lattice reduction.

---

## How to check it

```bash
cd rsa_formal
lake exe cache get      # prebuilt Mathlib for the pinned toolchain
lake build              # builds Challenge, RSAFormal, Solution
lake env lean PrintAxioms.lean
lake env lean Examples.lean
```

Toolchain `leanprover/lean4:v4.36.0`, Mathlib `v4.36.0`, both pinned in `lean-toolchain` and
`lake-lock.json`. Full build from a cold Mathlib cache takes about three minutes on 32 cores.

### Axiom audit

Verbatim output of `PrintAxioms.lean`:

```
'RSAFormal.rsa_correct' depends on axioms: [propext, Classical.choice, Quot.sound]
'RSAFormal.rsa_correct_unbounded' depends on axioms: [propext, Classical.choice, Quot.sound]
'RSAFormal.fermat_sq_identity' depends on axioms: [propext, Quot.sound]
'RSAFormal.fermat_gap' depends on axioms: [propext, Classical.choice, Quot.sound]
'RSAFormal.fermat_witness' depends on axioms: [propext, Classical.choice, Quot.sound]
'RSAFormal.fermat_witness_classification' depends on axioms: [propext, Classical.choice, Quot.sound]
'RSAFormal.fermat_minimal' depends on axioms: [propext, Classical.choice, Quot.sound]
'RSAFormal.prime_mul_not_square' depends on axioms: [propext, Classical.choice, Quot.sound]
'RSAFormal.fermat_scan_start' depends on axioms: [propext, Classical.choice, Quot.sound]
'RSAFormal.fermat_sqrt_le_mid' depends on axioms: [propext, Classical.choice, Quot.sound]
'RSAFormal.fermat_iteration_count' depends on axioms: [propext, Classical.choice, Quot.sound]
'RSAFormal.fermat_steps_eq_floor' depends on axioms: [propext, Classical.choice, Quot.sound]
'RSAFormal.fermat_zero_steps_iff' depends on axioms: [propext, Classical.choice, Quot.sound]
'RSAFormal.fermat_constant_value' depends on axioms: [propext, Classical.choice, Quot.sound]
'RSAFormal.fermat_constant_reciprocal' depends on axioms: [propext, Classical.choice, Quot.sound]
```

Only Lean's three standard axioms. No `sorryAx`, no project-specific axiom, no `native_decide`
(which would trust the compiler rather than the kernel).

### Concrete instances

`Examples.lean` checks the theorems on small numbers by kernel evaluation: `p=3, q=5, e=d=3` and
`p=3, q=7, e=d=5` for RSA; `15, 35, 77` for the Fermat witness; and `303 = 3·101`, where
`k* = 52 − 18 = 34`, instantiated from `fermat_iteration_count` — step 33 fails, step 34 succeeds.

---

## What was not run

**Comparator was not run.** The [Comparator](https://github.com/leanprover/comparator) acceptance
bar replays the proofs in an independent kernel (`nanoda`) inside a `landrun` sandbox. That needs a
Landlock-capable kernel, which this build environment does not provide. `comparator.json` is
included and the statements are in the expected shape, but the independent-kernel check is
outstanding. Everything reported above comes from Lean's own kernel via `lake build` and
`#print axioms`.

**The statements are not checked against a paper.** Unlike the projects in `anthropics/formal-math`,
there is no published theorem here to be faithful to. The statements are the standard ones from
the textbooks; whether they match the phrasing in the RSA report is a reading exercise, and I wrote
both, so that check is not independent.

---

## Layout

```
Challenge.lean        trusted statement surface — 15 theorems, `sorry` for proofs, imports Mathlib only
Solution.lean         the same 15 statements, proved by delegation
RSAFormal/Lemmas.lean the arguments
Examples.lean         concrete instances, kernel-checked
PrintAxioms.lean      the axiom audit above
comparator.json       Comparator configuration (not run — see above)
```

`Challenge` and `Solution` are never imported together, so the names coincide without clashing.
That is the point: diffing the two files is how a reader sees what is claimed versus what is done.
