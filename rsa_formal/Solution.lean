/-
Copyright (c) 2026. Released under Apache 2.0 license as described in the file LICENSE.
SPDX-License-Identifier: Apache-2.0
-/
import RSAFormal.Lemmas

/-!
# Solution

The declarations of `Challenge.lean`, restated with proofs. Each one delegates to
`RSAFormal.Internals`, where the arguments live. `Challenge` and this file are
never imported together, so the names coincide without clashing; comparing the
two is the point.
-/

namespace RSAFormal

theorem fermat_sq_identity (p q : ℤ) : (p + q) ^ 2 - 4 * p * q = (q - p) ^ 2 :=
  Internals.fermat_sq_identity p q

theorem fermat_gap (p q : ℝ) (hp : 0 ≤ p) (hq : 0 ≤ q) :
    (p + q) / 2 - Real.sqrt (p * q) = (Real.sqrt q - Real.sqrt p) ^ 2 / 2 :=
  Internals.fermat_gap p q hp hq

theorem fermat_witness (p q : ℕ) (hpq : p ≤ q) (hp : p % 2 = 1) (hq : q % 2 = 1) :
    ∃ b : ℕ, ((p + q) / 2) ^ 2 = p * q + b ^ 2 :=
  Internals.fermat_witness p q hpq hp hq

theorem fermat_witness_classification (p q s b : ℕ) (hp : p.Prime) (hq : q.Prime)
    (h : s ^ 2 = p * q + b ^ 2) :
    s = (p + q) / 2 ∨ s = (p * q + 1) / 2 :=
  Internals.fermat_witness_classification p q s b hp hq h

theorem fermat_minimal (p q s b : ℕ) (hp : p.Prime) (hq : q.Prime)
    (h : s ^ 2 = p * q + b ^ 2) : (p + q) / 2 ≤ s :=
  Internals.fermat_minimal p q s b hp hq h

theorem prime_mul_not_square (p q : ℕ) (hp : p.Prime) (hq : q.Prime) (hne : p ≠ q) :
    ¬ ∃ r : ℕ, r ^ 2 = p * q :=
  Internals.prime_mul_not_square p q hp hq hne

theorem fermat_scan_start (p q : ℕ) :
    p * q < (Nat.sqrt (p * q) + 1) ^ 2 ∧
    ∀ s, p * q < s ^ 2 → Nat.sqrt (p * q) + 1 ≤ s :=
  Internals.fermat_scan_start p q

theorem fermat_sqrt_le_mid (p q : ℕ) (hne : p ≠ q) (hp2 : p % 2 = 1) (hq2 : q % 2 = 1) :
    Nat.sqrt (p * q) + 1 ≤ (p + q) / 2 :=
  Internals.fermat_sqrt_le_mid p q hne hp2 hq2

theorem fermat_iteration_count (p q : ℕ) (hp : p.Prime) (hq : q.Prime) (hpq : p < q)
    (hp2 : p % 2 = 1) (hq2 : q % 2 = 1) :
    (∀ j : ℕ, j < (p + q) / 2 - (Nat.sqrt (p * q) + 1) →
      ¬ ∃ b : ℕ, (Nat.sqrt (p * q) + 1 + j) ^ 2 = p * q + b ^ 2) ∧
    (∃ b : ℕ,
      (Nat.sqrt (p * q) + 1 + ((p + q) / 2 - (Nat.sqrt (p * q) + 1))) ^ 2
        = p * q + b ^ 2) :=
  Internals.fermat_iteration_count p q hp hq hpq hp2 hq2

theorem fermat_steps_eq_floor (p q : ℕ) (hp : p.Prime) (hq : q.Prime) (hpq : p < q)
    (hp2 : p % 2 = 1) (hq2 : q % 2 = 1) :
    (((p + q) / 2 - (Nat.sqrt (p * q) + 1) : ℕ) : ℤ)
      = ⌊((Real.sqrt q - Real.sqrt p) ^ 2 / 2 : ℝ)⌋ :=
  Internals.fermat_steps_eq_floor p q hp hq hpq hp2 hq2

theorem fermat_zero_steps_iff (p q : ℕ) (hp : p.Prime) (hq : q.Prime) (hpq : p < q)
    (hp2 : p % 2 = 1) (hq2 : q % 2 = 1) :
    (p + q) / 2 - (Nat.sqrt (p * q) + 1) = 0 ↔ (q - p) ^ 2 < 4 * (p + q - 1) :=
  Internals.fermat_zero_steps_iff p q hp hq hpq hp2 hq2

theorem fermat_constant_value :
    (4 / 3 : ℝ) * (2 * Real.sqrt 2 - 1) * (Real.sqrt 2 - 1) - 1
      = (17 - 12 * Real.sqrt 2) / 3 :=
  Internals.fermat_constant_value

theorem fermat_constant_reciprocal :
    1 / ((17 - 12 * Real.sqrt 2) / 3) = 51 + 36 * Real.sqrt 2 :=
  Internals.fermat_constant_reciprocal

theorem rsa_correct (p q e d m : ℕ) (hp : p.Prime) (hq : q.Prime) (hne : p ≠ q)
    (hm : m < p * q) (h : e * d ≡ 1 [MOD (p - 1) * (q - 1)]) :
    (m ^ e) ^ d ≡ m [MOD p * q] :=
  Internals.rsa_correct p q e d m hp hq hne hm h

theorem rsa_correct_unbounded (p q e d m : ℕ) (hp : p.Prime) (hq : q.Prime) (hne : p ≠ q)
    (h : e * d ≡ 1 [MOD (p - 1) * (q - 1)]) :
    (m ^ e) ^ d ≡ m [MOD p * q] :=
  Internals.rsa_correct_unbounded p q e d m hp hq hne h

end RSAFormal
