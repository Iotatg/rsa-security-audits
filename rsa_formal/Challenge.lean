/-
Copyright (c) 2026. Released under Apache 2.0 license as described in the file LICENSE.
SPDX-License-Identifier: Apache-2.0
-/
import Mathlib

/-!
# Trusted statement surface

This file states, with `sorry` in place of proofs, every theorem this project
claims. It imports Mathlib and nothing else, so a reader who has read this file
and knows Mathlib knows exactly what is being claimed.

`Solution.lean` restates the same declarations and proves them. The two files
are never imported together: `Challenge` is what you audit, `Solution` is what
is checked against it.

## Scope

What is proved here is *correctness*: that RSA decryption inverts encryption,
and the arithmetic identities the report's Fermat section rests on.

What is **not** proved, and cannot be proved in this framework, is *security*:
that recovering `m` from `(n, e, c)` is hard. That is a statement about the
absence of algorithms, not about the truth of a formula. No formalization
settles it, and none of the theorems below bears on it.
-/

namespace RSAFormal

/-! ## Fermat's factorization method -/

/-- The polynomial identity `(p+q)² − 4pq = (q−p)²`, over `ℤ` so that the
subtraction is genuine rather than truncated at zero. -/
theorem fermat_sq_identity (p q : ℤ) : (p + q) ^ 2 - 4 * p * q = (q - p) ^ 2 := by
  sorry

/-- The gap identity used by Fermat's method: the distance from the midpoint
`(p+q)/2` to `√(pq)` is exactly half the squared difference of the roots. -/
theorem fermat_gap (p q : ℝ) (hp : 0 ≤ p) (hq : 0 ≤ q) :
    (p + q) / 2 - Real.sqrt (p * q) = (Real.sqrt q - Real.sqrt p) ^ 2 / 2 := by
  sorry

/-- For odd `p ≤ q`, the midpoint is a Fermat witness: subtracting `p*q` from
its square leaves a perfect square. This is why the scan terminates. -/
theorem fermat_witness (p q : ℕ) (hpq : p ≤ q) (hp : p % 2 = 1) (hq : q % 2 = 1) :
    ∃ b : ℕ, ((p + q) / 2) ^ 2 = p * q + b ^ 2 := by
  sorry

/-- **Classification of witnesses.** If `s² = p*q + b²` for primes `p, q`, then
`s` is either the midpoint `(p+q)/2` or the trivial witness `(p*q+1)/2`. -/
theorem fermat_witness_classification (p q s b : ℕ) (hp : p.Prime) (hq : q.Prime)
    (h : s ^ 2 = p * q + b ^ 2) :
    s = (p + q) / 2 ∨ s = (p * q + 1) / 2 := by
  sorry

/-- **Minimality.** Every Fermat witness is at least the midpoint. -/
theorem fermat_minimal (p q s b : ℕ) (hp : p.Prime) (hq : q.Prime)
    (h : s ^ 2 = p * q + b ^ 2) : (p + q) / 2 ≤ s := by
  sorry

/-- A product of two distinct primes is not a perfect square, so `Nat.sqrt (p*q) + 1`
is the ceiling of `√(p*q)` rather than the floor plus one. -/
theorem prime_mul_not_square (p q : ℕ) (hp : p.Prime) (hq : q.Prime) (hne : p ≠ q) :
    ¬ ∃ r : ℕ, r ^ 2 = p * q := by
  sorry

/-- `⌈√n⌉`, written as `Nat.sqrt n + 1`, is the least `s` with `n < s²`. -/
theorem fermat_scan_start (p q : ℕ) :
    p * q < (Nat.sqrt (p * q) + 1) ^ 2 ∧
    ∀ s, p * q < s ^ 2 → Nat.sqrt (p * q) + 1 ≤ s := by
  sorry

/-- For odd distinct `p, q`, the scan start is at most the midpoint. -/
theorem fermat_sqrt_le_mid (p q : ℕ) (hne : p ≠ q) (hp2 : p % 2 = 1) (hq2 : q % 2 = 1) :
    Nat.sqrt (p * q) + 1 ≤ (p + q) / 2 := by
  sorry

/-- **The iteration count.** The first `s ≥ ⌈√n⌉` with `s² − n` a perfect square
is `s = (p+q)/2`, so the scan takes exactly `k* = (p+q)/2 − ⌈√n⌉` steps. -/
theorem fermat_iteration_count (p q : ℕ) (hp : p.Prime) (hq : q.Prime) (hpq : p < q)
    (hp2 : p % 2 = 1) (hq2 : q % 2 = 1) :
    (∀ j : ℕ, j < (p + q) / 2 - (Nat.sqrt (p * q) + 1) →
      ¬ ∃ b : ℕ, (Nat.sqrt (p * q) + 1 + j) ^ 2 = p * q + b ^ 2) ∧
    (∃ b : ℕ,
      (Nat.sqrt (p * q) + 1 + ((p + q) / 2 - (Nat.sqrt (p * q) + 1))) ^ 2
        = p * q + b ^ 2) := by
  sorry

/-- **The Fermat cost law.** The step count is the floor of half the squared
difference of the square roots: `k* = ⌊(√q − √p)²/2⌋`, with no ceiling and no
error term. -/
theorem fermat_steps_eq_floor (p q : ℕ) (hp : p.Prime) (hq : q.Prime) (hpq : p < q)
    (hp2 : p % 2 = 1) (hq2 : q % 2 = 1) :
    (((p + q) / 2 - (Nat.sqrt (p * q) + 1) : ℕ) : ℤ)
      = ⌊((Real.sqrt q - Real.sqrt p) ^ 2 / 2 : ℝ)⌋ := by
  sorry

/-- **Zero steps.** The first trial succeeds exactly when
`(q−p)² < 4(p+q−1)`. -/
theorem fermat_zero_steps_iff (p q : ℕ) (hp : p.Prime) (hq : q.Prime) (hpq : p < q)
    (hp2 : p % 2 = 1) (hq2 : q % 2 = 1) :
    (p + q) / 2 - (Nat.sqrt (p * q) + 1) = 0 ↔ (q - p) ^ 2 < 4 * (p + q - 1) := by
  sorry

/-! ## The expectation constant from the smoothness audit -/

/-- `(4/3)(2√2 − 1)(√2 − 1) − 1 = (17 − 12√2)/3`. -/
theorem fermat_constant_value :
    (4 / 3 : ℝ) * (2 * Real.sqrt 2 - 1) * (Real.sqrt 2 - 1) - 1
      = (17 - 12 * Real.sqrt 2) / 3 := by
  sorry

/-- The reciprocal, `51 + 36√2`, which is the form the note quotes. -/
theorem fermat_constant_reciprocal :
    1 / ((17 - 12 * Real.sqrt 2) / 3) = 51 + 36 * Real.sqrt 2 := by
  sorry

/-! ## RSA correctness -/

/-- **RSA correctness.** For distinct primes `p, q`, a modulus `n = p*q`, and
exponents with `e*d ≡ 1 (mod (p−1)(q−1))`, decryption inverts encryption on
every message below `n`. -/
theorem rsa_correct (p q e d m : ℕ) (hp : p.Prime) (hq : q.Prime) (hne : p ≠ q)
    (_hm : m < p * q) (h : e * d ≡ 1 [MOD (p - 1) * (q - 1)]) :
    (m ^ e) ^ d ≡ m [MOD p * q] := by
  sorry

/-- The same without the message bound: the congruence holds for every `m`. -/
theorem rsa_correct_unbounded (p q e d m : ℕ) (hp : p.Prime) (hq : q.Prime) (hne : p ≠ q)
    (h : e * d ≡ 1 [MOD (p - 1) * (q - 1)]) :
    (m ^ e) ^ d ≡ m [MOD p * q] := by
  sorry

end RSAFormal
