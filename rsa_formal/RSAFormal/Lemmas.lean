/-
Copyright (c) 2026. Released under Apache 2.0 license as described in the file LICENSE.
SPDX-License-Identifier: Apache-2.0

Internal lemmas. These carry the proofs; `Challenge.lean` restates the same
statements with `sorry`, and `Solution.lean` connects the two.
-/
import Mathlib

namespace RSAFormal
namespace Internals

/-! ## 1. Fermat's factorization identity

Writing `n = p*q` and `s = (p+q)/2`, the quantity `s² - n` is a perfect square.
That is why scanning upward from `⌈√n⌉` finds a factor pair when `p` and `q`
are close. -/

/-- The polynomial identity `(p+q)² - 4pq = (q-p)²`, over `ℤ` so the
subtraction is genuine rather than truncated at zero. -/
theorem fermat_sq_identity (p q : ℤ) : (p + q) ^ 2 - 4 * p * q = (q - p) ^ 2 := by
  ring

/-- The same identity in the form the algorithm uses: the gap between the
midpoint and `√n` is exactly half the squared difference of the square roots.
This is the identity stated in the note as `(p+q)/2 - √n = (√q - √p)²/2`. -/
theorem fermat_gap (p q : ℝ) (hp : 0 ≤ p) (hq : 0 ≤ q) :
    (p + q) / 2 - Real.sqrt (p * q) = (Real.sqrt q - Real.sqrt p) ^ 2 / 2 := by
  have hmul : Real.sqrt (p * q) = Real.sqrt p * Real.sqrt q := Real.sqrt_mul hp q
  have hp' : Real.sqrt p ^ 2 = p := Real.sq_sqrt hp
  have hq' : Real.sqrt q ^ 2 = q := Real.sq_sqrt hq
  rw [hmul]
  nlinarith [Real.sqrt_nonneg p, Real.sqrt_nonneg q]

/-- For odd `p ≤ q`, the midpoint `(p+q)/2` is a Fermat witness: subtracting
`p*q` leaves a perfect square. -/
theorem fermat_witness (p q : ℕ) (hpq : p ≤ q) (hp : p % 2 = 1) (hq : q % 2 = 1) :
    ∃ b : ℕ, ((p + q) / 2) ^ 2 = p * q + b ^ 2 := by
  refine ⟨(q - p) / 2, ?_⟩
  have h2 : (p + q) % 2 = 0 := by omega
  have h3 : (q - p) % 2 = 0 := by omega
  have h4 : (p + q) / 2 * 2 = p + q := Nat.div_mul_cancel (Nat.dvd_of_mod_eq_zero h2)
  have h5 : (q - p) / 2 * 2 = q - p := Nat.div_mul_cancel (Nat.dvd_of_mod_eq_zero h3)
  have h6 : p * q ≤ ((p + q) / 2) ^ 2 := by nlinarith
  nlinarith [Nat.sub_add_cancel hpq]

/-! ### 1b. Minimality — the midpoint is the *first* witness

`fermat_witness` says the midpoint is *a* witness. The report's Theorem 2 says it
is the *first* one, and therefore that the scan takes exactly
`k* = (p+q)/2 − ⌈√n⌉` steps. That needs the classification of witnesses: if
`s² − n` is a square then `n = (s+b)(s−b)`, and the only factorisations of `pq`
are `1 · pq` and `p · q`. So the only two witnesses are the trivial one and the
midpoint. -/

/-- **Classification of witnesses.** If `s² = p*q + b²` for primes `p, q`, then
`s` is either the Fermat midpoint `(p+q)/2` or the trivial witness `(p*q+1)/2`.
The proof is the factorisation `p*q = (s+b)(s−b)` and primality. -/
theorem fermat_witness_classification (p q s b : ℕ) (hp : p.Prime) (hq : q.Prime)
    (h : s ^ 2 = p * q + b ^ 2) :
    s = (p + q) / 2 ∨ s = (p * q + 1) / 2 := by
  have hb : b ≤ s := by nlinarith [hp.two_le, hq.two_le]
  have hfac : (s + b) * (s - b) = p * q := by
    have h1 : s ^ 2 - b ^ 2 = p * q := by omega
    rw [sq_tsub_sq] at h1
    linarith
  have hsum : (s - b) + (s + b) = 2 * s := by omega
  have hpdvd : p ∣ (s - b) * (s + b) := by
    rw [mul_comm]; exact hfac ▸ dvd_mul_right p q
  rcases hp.dvd_mul.mp hpdvd with hpa | hpc
  · obtain ⟨k, hk⟩ := hpa
    have hkC : k * (s + b) = q := by
      have hh : p * (k * (s + b)) = p * q := by
        calc p * (k * (s + b)) = (s - b) * (s + b) := by rw [hk]; ring
          _ = p * q := by rw [mul_comm (s - b)]; exact hfac
      exact Nat.mul_left_cancel hp.pos hh
    rcases hq.eq_one_or_self_of_dvd k ⟨s + b, hkC.symm⟩ with h1 | h1
    · have hA : s - b = p := by rw [hk, h1, mul_one]
      have hC : s + b = q := by rw [h1, one_mul] at hkC; exact hkC
      left; omega
    · have hA : s - b = p * q := by rw [hk, h1]
      have hC : s + b = 1 := Nat.mul_left_cancel hq.pos (by rw [h1] at hkC; simpa using hkC)
      right; omega
  · obtain ⟨k, hk⟩ := hpc
    have hkA : k * (s - b) = q := by
      have hh : p * (k * (s - b)) = p * q := by
        calc p * (k * (s - b)) = (s + b) * (s - b) := by rw [hk]; ring
          _ = p * q := hfac
      exact Nat.mul_left_cancel hp.pos hh
    rcases hq.eq_one_or_self_of_dvd k ⟨s - b, hkA.symm⟩ with h1 | h1
    · have hA : s - b = q := by rw [h1, one_mul] at hkA; exact hkA
      have hC : s + b = p := by rw [hk, h1, mul_one]
      left; omega
    · have hA : s - b = 1 := Nat.mul_left_cancel hq.pos (by rw [h1] at hkA; simpa using hkA)
      have hC : s + b = p * q := by rw [hk, h1]
      right; omega

/-- **Minimality.** Every Fermat witness is at least the midpoint, so the
midpoint is the first one. -/
theorem fermat_minimal (p q s b : ℕ) (hp : p.Prime) (hq : q.Prime)
    (h : s ^ 2 = p * q + b ^ 2) : (p + q) / 2 ≤ s := by
  rcases fermat_witness_classification p q s b hp hq h with h1 | h1
  · rw [h1]
  · rw [h1]
    have hle : p + q ≤ p * q + 1 := by nlinarith [hp.two_le, hq.two_le]
    exact Nat.div_le_div_right hle

/-- A product of two distinct primes is not a perfect square. This is what makes
`Nat.sqrt (p*q) + 1` equal to `⌈√(p*q)⌉`: the ceiling is one above the floor
exactly when `p*q` is not a square. -/
theorem prime_mul_not_square (p q : ℕ) (hp : p.Prime) (hq : q.Prime) (hne : p ≠ q) :
    ¬ ∃ r : ℕ, r ^ 2 = p * q := by
  rintro ⟨r, hr⟩
  have hpdvd : p ∣ r ^ 2 := by rw [hr]; exact dvd_mul_right p q
  have hpr : p ∣ r := hp.dvd_of_dvd_pow hpdvd
  obtain ⟨k, hk⟩ := hpr
  have hr2 : (p * k) ^ 2 = p * q := by rw [← hk]; exact hr
  have hpk : p * k ^ 2 = q := by
    have hh : p * (p * k ^ 2) = p * q := by nlinarith
    exact Nat.mul_left_cancel hp.pos hh
  have hpq : p ∣ q := ⟨k ^ 2, hpk.symm⟩
  rcases hq.eq_one_or_self_of_dvd p hpq with h1 | h1
  · exact hp.ne_one h1
  · exact hne h1

/-- The scan start `⌈√n⌉ = Nat.sqrt n + 1` is the least `s` with `n < s²`.
This is the `⌈√n⌉` of the report's Theorem 2, stated without a ceiling
operator: for non-square `n` the two coincide. -/
theorem fermat_scan_start (p q : ℕ) :
    p * q < (Nat.sqrt (p * q) + 1) ^ 2 ∧
    ∀ s, p * q < s ^ 2 → Nat.sqrt (p * q) + 1 ≤ s := by
  refine ⟨?_, ?_⟩
  · simpa [pow_two] using Nat.lt_succ_sqrt (p * q)
  · intro s hs
    have := Nat.sqrt_lt'.mpr hs
    omega

/-- For odd distinct `p, q`, the scan start is at most the midpoint. -/
theorem fermat_sqrt_le_mid (p q : ℕ) (hne : p ≠ q) (hp2 : p % 2 = 1) (hq2 : q % 2 = 1) :
    Nat.sqrt (p * q) + 1 ≤ (p + q) / 2 := by
  have h2 : (p + q) % 2 = 0 := by omega
  have hmid : (p + q) / 2 * 2 = p + q := Nat.div_mul_cancel (Nat.dvd_of_mod_eq_zero h2)
  have hlt2 : p * q < ((p + q) / 2) ^ 2 := by
    rcases lt_or_gt_of_ne hne with hpq | hqp
    · nlinarith
    · nlinarith
  have := Nat.sqrt_lt'.mpr hlt2
  omega

/-- **The iteration count.** Scanning `s = ⌈√n⌉, ⌈√n⌉+1, …` and testing whether
`s² − n` is a perfect square, the first success is at `s = (p+q)/2`. So the
number of steps is exactly

  `k* = (p+q)/2 − ⌈√n⌉ = (p+q)/2 − (Nat.sqrt (p*q) + 1)`.

This is Theorem 2 of the report, and it is now proved rather than simulated:
the first conjunct says every earlier step fails, the second says the step at
`k*` succeeds. -/
theorem fermat_iteration_count (p q : ℕ) (hp : p.Prime) (hq : q.Prime) (hpq : p < q)
    (hp2 : p % 2 = 1) (hq2 : q % 2 = 1) :
    (∀ j : ℕ, j < (p + q) / 2 - (Nat.sqrt (p * q) + 1) →
      ¬ ∃ b : ℕ, (Nat.sqrt (p * q) + 1 + j) ^ 2 = p * q + b ^ 2) ∧
    (∃ b : ℕ,
      (Nat.sqrt (p * q) + 1 + ((p + q) / 2 - (Nat.sqrt (p * q) + 1))) ^ 2
        = p * q + b ^ 2) := by
  have hle := fermat_sqrt_le_mid p q (ne_of_lt hpq) hp2 hq2
  constructor
  · intro j hj
    rintro ⟨b, hb⟩
    have := fermat_minimal p q _ b hp hq hb
    omega
  · have hsum : Nat.sqrt (p * q) + 1 + ((p + q) / 2 - (Nat.sqrt (p * q) + 1)) = (p + q) / 2 := by
      omega
    rw [hsum]
    exact fermat_witness p q (le_of_lt hpq) hp2 hq2

/-! ### 1c. The cost law

The step count has a closed form that involves no ceiling: it is the floor of
half the squared difference of the square roots. Everything quantitative about
Fermat's method follows from this one identity — the expectation, the
distribution, and the criterion for zero steps. -/

/-- **The Fermat cost law.** `k* = ⌊(√q − √p)²/2⌋`. No ceiling, no `O(1)`:
the scan starts at `⌈√n⌉`, the midpoint `(p+q)/2` is a whole number, and
`⌊m − √n⌋ = m − ⌈√n⌉` for integer `m`. -/
theorem fermat_steps_eq_floor (p q : ℕ) (hp : p.Prime) (hq : q.Prime) (hpq : p < q)
    (hp2 : p % 2 = 1) (hq2 : q % 2 = 1) :
    (((p + q) / 2 - (Nat.sqrt (p * q) + 1) : ℕ) : ℤ)
      = ⌊((Real.sqrt q - Real.sqrt p) ^ 2 / 2 : ℝ)⌋ := by
  have hne : p ≠ q := ne_of_lt hpq
  have hnsq := prime_mul_not_square p q hp hq hne
  have hle : Nat.sqrt (p * q) + 1 ≤ (p + q) / 2 := fermat_sqrt_le_mid p q hne hp2 hq2
  have hgap : ((p + q : ℕ) : ℝ) / 2 - Real.sqrt ((p * q : ℕ) : ℝ)
      = ((Real.sqrt q - Real.sqrt p) ^ 2 / 2 : ℝ) := by
    have h := fermat_gap (p : ℝ) (q : ℝ) (by positivity) (by positivity)
    rw [← h]
    push_cast
    ring_nf
  have hcast2 : ((p + q : ℕ) : ℝ) / 2 = (((p + q) / 2 : ℕ) : ℝ) := by
    have h2 : (p + q) % 2 = 0 := by omega
    have hd : (p + q) / 2 * 2 = p + q := Nat.div_mul_cancel (Nat.dvd_of_mod_eq_zero h2)
    have : ((((p + q) / 2 : ℕ)) : ℝ) * 2 = ((p + q : ℕ) : ℝ) := by exact_mod_cast hd
    linarith
  have hgap' : (((p + q) / 2 : ℕ) : ℝ) - Real.sqrt ((p * q : ℕ) : ℝ)
      = ((Real.sqrt q - Real.sqrt p) ^ 2 / 2 : ℝ) := by
    rw [← hcast2]
    exact hgap
  have hs1' : Nat.sqrt (p * q) ^ 2 < p * q := by
    rcases lt_or_eq_of_le (Nat.sqrt_le' (p * q)) with h | h
    · exact h
    · exact absurd ⟨Nat.sqrt (p * q), h⟩ hnsq
  have hs2 : p * q < (Nat.sqrt (p * q) + 1) ^ 2 := by
    simpa [pow_two] using Nat.lt_succ_sqrt (p * q)
  have hlow : ((Nat.sqrt (p * q) : ℕ) : ℝ) < Real.sqrt ((p * q : ℕ) : ℝ) := by
    rw [← Real.sqrt_sq (by positivity : (0:ℝ) ≤ ((Nat.sqrt (p * q) : ℕ) : ℝ))]
    exact Real.sqrt_lt_sqrt (by positivity) (by exact_mod_cast hs1')
  have hhigh : Real.sqrt ((p * q : ℕ) : ℝ) < ((Nat.sqrt (p * q) : ℕ) : ℝ) + 1 := by
    have h0 : Real.sqrt ((p * q : ℕ) : ℝ) < ((Nat.sqrt (p * q) + 1 : ℕ) : ℝ) := by
      rw [← Real.sqrt_sq (by positivity : (0:ℝ) ≤ ((Nat.sqrt (p * q) + 1 : ℕ) : ℝ))]
      exact Real.sqrt_lt_sqrt (by positivity) (by exact_mod_cast hs2)
    rw [Nat.cast_add, Nat.cast_one] at h0
    linarith
  symm
  rw [Int.floor_eq_iff]
  constructor
  · rw [Int.cast_natCast, Nat.cast_sub hle, Nat.cast_add, Nat.cast_one]
    linarith [hgap', hlow, hhigh]
  · rw [Int.cast_natCast, Nat.cast_sub hle, Nat.cast_add, Nat.cast_one]
    linarith [hgap', hlow, hhigh]

/-- **Zero steps.** Fermat succeeds at its first trial exactly when the gap is
small enough that `(q−p)² < 4(p+q−1)`. Equivalently `|q−p| < 2√(p+q)`, i.e.
the primes agree to within about half their bit length. -/
theorem fermat_zero_steps_iff (p q : ℕ) (hp : p.Prime) (hq : q.Prime) (hpq : p < q)
    (hp2 : p % 2 = 1) (hq2 : q % 2 = 1) :
    (p + q) / 2 - (Nat.sqrt (p * q) + 1) = 0 ↔ (q - p) ^ 2 < 4 * (p + q - 1) := by
  have hle := fermat_sqrt_le_mid p q (ne_of_lt hpq) hp2 hq2
  have hnsq := prime_mul_not_square p q hp hq (ne_of_lt hpq)
  have h2 : (p + q) % 2 = 0 := by omega
  have hm : (p + q) / 2 * 2 = p + q := Nat.div_mul_cancel (Nat.dvd_of_mod_eq_zero h2)
  have hge : 1 ≤ (p + q) / 2 := by omega
  have hqp : p ≤ q := le_of_lt hpq
  have hmR : (((p + q) / 2 : ℕ) : ℝ) * 2 = (p : ℝ) + q := by exact_mod_cast hm
  have hm2R : (4 : ℝ) * (((p + q) / 2 : ℕ) : ℝ) ^ 2 = ((p : ℝ) + q) ^ 2 := by
    nlinarith [hmR]
  have htR : ((q - p : ℕ) : ℝ) = (q : ℝ) - p := by rw [Nat.cast_sub hqp]
  have hkeyR : ((q : ℝ) - p) ^ 2 + 4 * p * q = ((p : ℝ) + q) ^ 2 := by ring
  have hsubR : ((p + q - 1 : ℕ) : ℝ) = (p : ℝ) + q - 1 := by
    rw [Nat.cast_sub (by omega : 1 ≤ p + q), Nat.cast_add, Nat.cast_one]
  have hpqR : ((p * q : ℕ) : ℝ) = (p : ℝ) * q := by push_cast; ring
  have hc : (((p + q) / 2 - 1 : ℕ) : ℝ) = (((p + q) / 2 : ℕ) : ℝ) - 1 := by
    rw [Nat.cast_sub hge, Nat.cast_one]
  constructor
  · intro hk
    have h1 : (p + q) / 2 ≤ Nat.sqrt (p * q) + 1 := by omega
    have h2' : (p + q) / 2 - 1 ≤ Nat.sqrt (p * q) := by omega
    have h3 : ((p + q) / 2 - 1) ^ 2 ≤ p * q := Nat.le_sqrt'.mp h2'
    have h4 : ((p + q) / 2 - 1) ^ 2 < p * q := by
      rcases lt_or_eq_of_le h3 with h | h
      · exact h
      · exact absurd ⟨(p + q) / 2 - 1, h⟩ hnsq
    have h4R : ((((p + q) / 2 : ℕ) : ℝ) - 1) ^ 2 < ((p * q : ℕ) : ℝ) := by
      have h4' : (((p + q) / 2 - 1 : ℕ) : ℝ) ^ 2 < ((p * q : ℕ) : ℝ) := by exact_mod_cast h4
      rw [hc] at h4'
      exact h4'
    have goalR : (((q - p) ^ 2 : ℕ) : ℝ) < ((4 * (p + q - 1) : ℕ) : ℝ) := by
      push_cast [hsubR, htR]
      nlinarith [h4R, hpqR, hmR, hm2R, hkeyR]
    exact_mod_cast goalR
  · intro hlt
    have hltR : (((q - p) ^ 2 : ℕ) : ℝ) < ((4 * (p + q - 1) : ℕ) : ℝ) := by exact_mod_cast hlt
    push_cast [hsubR, htR] at hltR
    have h4R : ((((p + q) / 2 : ℕ) : ℝ) - 1) ^ 2 < ((p * q : ℕ) : ℝ) := by
      nlinarith [hltR, hpqR, hmR, hm2R, hkeyR]
    have h4' : (((p + q) / 2 - 1 : ℕ) : ℝ) ^ 2 < ((p * q : ℕ) : ℝ) := by
      rw [hc]
      exact h4R
    have h4 : ((p + q) / 2 - 1) ^ 2 < p * q := by exact_mod_cast h4'
    have h3 : ((p + q) / 2 - 1) ^ 2 ≤ p * q := le_of_lt h4
    have h2' : (p + q) / 2 - 1 ≤ Nat.sqrt (p * q) := Nat.le_sqrt'.mpr h3
    omega

/-! ## 2. The constant in the Fermat expectation

The note's Proposition 3 evaluates an expectation by an integral substitution
`s = √(1+U)`. The arithmetic core is that
`(4/3)(2√2 − 1)(√2 − 1) − 1 = (17 − 12√2)/3`, whose reciprocal is `51 + 36√2`. -/

/-- The value of the expectation. -/
theorem fermat_constant_value :
    (4 / 3 : ℝ) * (2 * Real.sqrt 2 - 1) * (Real.sqrt 2 - 1) - 1
      = (17 - 12 * Real.sqrt 2) / 3 := by
  have h2 : Real.sqrt 2 ^ 2 = (2 : ℝ) := Real.sq_sqrt (by norm_num)
  nlinarith [Real.sqrt_nonneg 2]

/-- The reciprocal constant `51 + 36√2`, which is how the note states it. -/
theorem fermat_constant_reciprocal :
    1 / ((17 - 12 * Real.sqrt 2) / 3) = 51 + 36 * Real.sqrt 2 := by
  have h2 : Real.sqrt 2 ^ 2 = (2 : ℝ) := Real.sq_sqrt (by norm_num)
  have hpos : (0 : ℝ) < 17 - 12 * Real.sqrt 2 := by nlinarith [Real.sqrt_nonneg 2]
  field_simp
  nlinarith [Real.sqrt_nonneg 2]

/-! ## 3. RSA correctness

If `n = p*q` for distinct primes and `e*d ≡ 1 (mod φ(n))`, then raising to `e`
and then to `d` returns every message modulo `n`. -/

/-- One prime's worth of the argument: `m^(1 + (p−1)·t) ≡ m (mod p)`. -/
theorem pow_one_add_mul_pred_modEq (p m t : ℕ) (hp : p.Prime) :
    m ^ (1 + (p - 1) * t) ≡ m [MOD p] := by
  have hp2 : 2 ≤ p := hp.two_le
  by_cases hdvd : p ∣ m
  · have h0 : m % p = 0 := Nat.mod_eq_zero_of_dvd hdvd
    have hdvd' : p ∣ m ^ (1 + (p - 1) * t) := dvd_pow hdvd (by omega)
    rw [Nat.ModEq, Nat.mod_eq_zero_of_dvd hdvd', h0]
  · have hcop : m.Coprime p := ((hp.coprime_iff_not_dvd).mpr hdvd).symm
    have htot : p.totient = p - 1 := Nat.totient_prime hp
    have h1 : m ^ (p - 1) ≡ 1 [MOD p] := by
      have := Nat.ModEq.pow_totient hcop
      rwa [htot] at this
    have h2 : (m ^ (p - 1)) ^ t ≡ 1 [MOD p] := by simpa using h1.pow t
    have hsplit : m ^ (1 + (p - 1) * t) = m * (m ^ (p - 1)) ^ t := by
      rw [pow_add, pow_one, pow_mul]
    rw [hsplit]
    simpa using (Nat.ModEq.refl m (n := p)).mul h2

/-- **RSA correctness, unbounded form.** The textbook statement carries the
hypothesis `m < n`. It is not needed: the congruence holds for every natural
number `m`, because the proof is a congruence argument modulo `p` and modulo
`q` separately, and the Chinese remainder theorem does not care about size.
This is a small but genuine sharpening of the standard statement. -/
theorem rsa_correct_unbounded (p q e d m : ℕ) (hp : p.Prime) (hq : q.Prime) (hne : p ≠ q)
    (h : e * d ≡ 1 [MOD (p - 1) * (q - 1)]) :
    (m ^ e) ^ d ≡ m [MOD p * q] := by
  have hp2 : 2 ≤ p := hp.two_le
  have hq2 : 2 ≤ q := hq.two_le
  set φ := (p - 1) * (q - 1) with hφdef
  have hφ2 : 2 ≤ φ := by
    rw [hφdef]
    rcases eq_or_lt_of_le hp.two_le with hp2' | hp3
    · have hq3 : 3 ≤ q := by
        rcases eq_or_lt_of_le hq.two_le with hq2' | hq3
        · exact absurd (by omega : p = q) hne
        · omega
      have hp1 : p - 1 = 1 := by omega
      rw [hp1, one_mul]; omega
    · have h1 : 2 ≤ p - 1 := by omega
      have h2 : 1 ≤ q - 1 := by omega
      calc 2 = 2 * 1 := by norm_num
        _ ≤ (p - 1) * (q - 1) := Nat.mul_le_mul h1 h2
  have hφ1 : 1 < φ := by omega
  -- From `e*d ≡ 1 (mod φ)` and `1 < φ`, write `e*d = φ*t + 1`.
  have hmod : e * d % φ = 1 := by
    have hh : e * d % φ = 1 % φ := h
    rw [hh, Nat.mod_eq_of_lt hφ1]
  obtain ⟨t, ht⟩ : ∃ t, e * d = φ * t + 1 := by
    refine ⟨e * d / φ, ?_⟩
    have := Nat.div_add_mod (e * d) φ
    rw [hmod] at this
    omega
  -- Rewrite `(m^e)^d` as `m^(1 + (p−1)·K)` and as `m^(1 + (q−1)·K')`.
  have hexp_p : (m ^ e) ^ d = m ^ (1 + (p - 1) * ((q - 1) * t)) := by
    rw [← pow_mul, ht, hφdef]
    congr 1
    ring
  have hexp_q : (m ^ e) ^ d = m ^ (1 + (q - 1) * ((p - 1) * t)) := by
    rw [← pow_mul, ht, hφdef]
    congr 1
    ring
  have h1 : (m ^ e) ^ d ≡ m [MOD p] := by
    rw [hexp_p]; exact pow_one_add_mul_pred_modEq p m ((q - 1) * t) hp
  have h2 : (m ^ e) ^ d ≡ m [MOD q] := by
    rw [hexp_q]; exact pow_one_add_mul_pred_modEq q m ((p - 1) * t) hq
  -- Combine by CRT.
  have hcp : Nat.Coprime p q := (Nat.coprime_primes hp hq).mpr hne
  have hd1 : (p : ℤ) ∣ (m : ℤ) - ((m ^ e) ^ d : ℤ) := (Nat.modEq_iff_dvd).mp h1
  have hd2 : (q : ℤ) ∣ (m : ℤ) - ((m ^ e) ^ d : ℤ) := (Nat.modEq_iff_dvd).mp h2
  have hic : IsCoprime (p : ℤ) (q : ℤ) := by
    have h := (Nat.Coprime.isCoprime hcp).map (Int.castRingHom ℤ)
    simpa using h
  have hmul : ((p * q : ℕ) : ℤ) ∣ (m : ℤ) - ((m ^ e) ^ d : ℤ) := by
    rw [Nat.cast_mul]
    exact hic.mul_dvd hd1 hd2
  exact (Nat.modEq_iff_dvd).mpr hmul

/-- **RSA correctness**, in the form the report states it, with the message
bound. Follows from the unbounded form, which is why `hm` is unused. -/
theorem rsa_correct (p q e d m : ℕ) (hp : p.Prime) (hq : q.Prime) (hne : p ≠ q)
    (_hm : m < p * q) (h : e * d ≡ 1 [MOD (p - 1) * (q - 1)]) :
    (m ^ e) ^ d ≡ m [MOD p * q] :=
  rsa_correct_unbounded p q e d m hp hq hne h

end Internals
end RSAFormal
