/-
Concrete instances, checked by the kernel. These are sanity checks on the
statements, not proofs of anything new: the general theorems already cover
them. Small numbers are used so that `decide` can evaluate them.

The last block instantiates `fermat_iteration_count` at `p = 3, q = 101`,
where `k* = 34`; that shows the truncated subtraction in the statement is not
vacuous.
-/
import Solution

namespace RSAFormal

-- p = 3, q = 5, n = 15, φ = 8, e = 3, d = 3 since 3*3 = 9 ≡ 1 (mod 8).
example : (2 ^ 3) ^ 3 ≡ 2 [MOD 3 * 5] := by decide
example : (7 ^ 3) ^ 3 ≡ 7 [MOD 3 * 5] := by decide
example : (0 ^ 3) ^ 3 ≡ 0 [MOD 3 * 5] := by decide

-- p = 3, q = 7, n = 21, φ = 12, e = 5, d = 5 since 25 ≡ 1 (mod 12).
example : (11 ^ 5) ^ 5 ≡ 11 [MOD 3 * 7] := by decide
example : (20 ^ 5) ^ 5 ≡ 20 [MOD 3 * 7] := by decide

-- Fermat: 15 = 3*5, midpoint 4, and 4² - 15 = 1 = 1².
example : ((3 + 5) / 2) ^ 2 = 3 * 5 + 1 ^ 2 := by decide
-- 35 = 5*7, midpoint 6, and 6² - 35 = 1 = 1².
example : ((5 + 7) / 2) ^ 2 = 5 * 7 + 1 ^ 2 := by decide
-- 77 = 7*11, midpoint 9, and 9² - 77 = 4 = 2².
example : ((7 + 11) / 2) ^ 2 = 7 * 11 + 2 ^ 2 := by decide

-- Iteration count: 303 = 3*101. ⌈√303⌉ = 18, midpoint 52, so k* = 34.
example : Nat.sqrt 303 = 17 := by rw [eq_comm, Nat.eq_sqrt]; norm_num
example : Nat.sqrt 303 + 1 = 18 := by
  have h : Nat.sqrt 303 = 17 := by rw [eq_comm, Nat.eq_sqrt]; norm_num
  omega
example : (3 + 101) / 2 - (Nat.sqrt 303 + 1) = 34 := by norm_num
example : ((3 + 101) / 2) ^ 2 = 3 * 101 + 49 ^ 2 := by decide

-- The step just before the midpoint, s = 51, fails: 51² − 303 = 2298 lies
-- strictly between 47² and 48², so it is not a perfect square.
example : (47 : ℕ) ^ 2 < 51 ^ 2 - 303 ∧ 51 ^ 2 - 303 < 48 ^ 2 := by decide

-- The cost law, instantiated at 3·101: 34 steps, and 34 = floor(34.59...).
example : (((3 + 101) / 2 - (Nat.sqrt (3 * 101) + 1) : ℕ) : ℤ)
    = ⌊((Real.sqrt 101 - Real.sqrt 3) ^ 2 / 2 : ℝ)⌋ :=
  fermat_steps_eq_floor 3 101 (by norm_num) (by norm_num) (by norm_num)
    (by norm_num) (by norm_num)

-- Zero steps: 15 = 3·5 satisfies the gap criterion, 303 = 3·101 does not.
example : (5 - 3) ^ 2 < 4 * (3 + 5 - 1) := by decide
example : ¬ ((101 - 3) ^ 2 < 4 * (3 + 101 - 1)) := by decide

-- The theorem, instantiated: step 33 (s = 51) fails, step 34 (s = 52) succeeds.
example : ¬ ∃ b : ℕ, (18 + 33) ^ 2 = 303 + b ^ 2 := by
  have h := (fermat_iteration_count 3 101 (by norm_num) (by norm_num) (by norm_num)
    (by norm_num) (by norm_num)).1 33 (by norm_num)
  norm_num at h ⊢
  push Not at h ⊢
  exact h

example : ∃ b : ℕ, (18 + 34) ^ 2 = 303 + b ^ 2 := by
  have h := (fermat_iteration_count 3 101 (by norm_num) (by norm_num) (by norm_num)
    (by norm_num) (by norm_num)).2
  norm_num at h ⊢
  exact h

end RSAFormal
