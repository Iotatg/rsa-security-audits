# The Fermat cost law

A follow-up to [`../smoothness_audit`](../smoothness_audit), which computes `E[k*]`, the expected
number of Fermat iterations for a random semiprime. That note gets the mean right. This one does
three things it does not: it removes the `O(1)` from the cost formula, gives the whole
distribution rather than its first moment, and shows that the quoted constant is 7.9% low once
you condition on the modulus having the bit length a real key has.

Everything below is either proved or measured; nothing is quoted.

---

## Findings

| # | Finding | Status |
|---|---|---|
| 1 | `k* = ⌊(√q − √p)²/2⌋` exactly — no ceiling, no error term | **Theorem**, Lean-checked |
| 2 | `k* = 0` iff `(q−p)² < 4(p+q−1)`, i.e. the primes agree to within about half their bits | **Theorem**, Lean-checked |
| 3 | `k*/√n` converges to an explicit law: bounded, median `√n/203`, mean `√n/102`, max `√n/16.5` | **Theorem** + 400k-sample check |
| 4 | Conditioning `n` to have exactly `2b` bits — what key generation does — moves the constant from **101.91 to 109.93** | **Theorem** + prime check |
| 5 | Cost is a function of the factor ratio: `k*/√n = (√ρ−1)²/(2√ρ)`, `ρ = q/p`; `101.91` is the `ρ ≤ 2` case | Corollary of 1 |

---

## 1 · The identity

The audit's Theorem 2 gives `k* = (p+q)/2 − ⌈√n⌉`; its Proposition 3 then writes
`k* = (√q−√p)²/2 + O(1)` and averages. The `O(1)` is unnecessary. Because `(p+q)/2` is an
integer and `⌊m − x⌋ = m − ⌈x⌉` for integer `m`:

> **Theorem 1.** For odd primes `p < q`, with `n = pq`,
> `k* = ⌊(√q − √p)²/2⌋ = ⌊(q−p)² / (2(p+q+2√n))⌋`.

The second form is the first with `√q − √p = (q−p)/(√q+√p)` and `(√q+√p)² = p+q+2√n`. It says
the cost is the *squared gap* divided by about `8√n` — a quadratic law, not a linear one.

*Proof.* `fermat_gap` gives `(p+q)/2 − √n = (√q−√p)²/2`; the floor of `m − √n` is `m − ⌈√n⌉`
because `m` is an integer and `n` is not a perfect square. ∎

Checked on 300 draws at 12, 16 and 20 bits: 0 mismatches against a direct scan, and the
two algebraic forms agree to `1.8 × 10⁻¹¹`. Formalized as `fermat_steps_eq_floor` in
[`../rsa_formal`](../rsa_formal) (15 theorems, no `sorry`, axiom audit clean).

This is the hinge for everything else. The expectation is now a second moment,

  `E[k*] = E[(√q−√p)²]/2 + O(1)`,

and the distribution is the distribution of one explicit function of `p/q`.

## 2 · When the first trial works

Setting `k* = 0` in Theorem 1:

> **Theorem 2.** `k* = 0` ⟺ `(q−p)² < 4(p+q−1)` ⟺ `|q−p| < 2√(p+q)`.

For `b`-bit primes this reads `|q−p| ≲ 2√2 · n^{1/4} ≈ 2^{b/2+1.5}`: the primes must agree in
their top `b/2 − 1` bits or so. Verified on 1952 pairs, 558 of them zero-step, 0 mismatches
(`fermat_zero_steps_iff` in the Lean development).

## 3 · The law

Under the audit's model — `p = 2^{b−1}(1+U)`, `q = 2^{b−1}(1+V)`, `U, V` i.i.d. uniform — put
`s = √(1+U)`, `t = √(1+V)`. Then `√n = 2^{b−1}st` and

  `k*/√n = ½(t/s + s/t − 2) =: W`,  with `s, t` i.i.d., density `2s` on `[1, √2]`.

`W` is a function of the ratio `y = t/s` alone, and `y` has a closed-form CDF: for
`z ∈ [1, √2]`, with `a = 2/z² − 1`,

  `F_y(z) = (z²−1)a + z²a²/2 + 1 − a`.

Since `y` and `1/y` are identically distributed, the event `{W ≤ w}` is
`{y_− ≤ y ≤ y_+}` with `y_± = (1+w) ± √(w²+2w)`, and `y_− = 1/y_+`, so

> **Theorem 3.** `P(W ≤ w) = 2 F_y(y_+) − 1`, for `0 ≤ w ≤ W_max = (√2−1)²/(2√2) = 0.06066…`

The law is **bounded**. That is the structural fact the mean hides: there is no heavy tail,
because `t/s ≤ √2`. Evaluating the quantiles:

| quantile | `k*/√n` | as `√n /` |
|---|---|---|
| median | 0.004915 | 203.5 |
| 90% | 0.027740 | 36.0 |
| 99% | 0.048823 | 20.5 |
| 99.9% | 0.056774 | 17.6 |
| max | 0.060660 | 16.5 |
| **mean** | **0.009812** | **101.9** |

The mean sits at the 65th percentile, twice the median and 6.2× below the maximum. So the mean
is a *fair* summary here — within a factor of two of the typical case and a factor of six of the
worst — which is not what one expects of a cost distribution, and is worth saying because the
opposite is usually true.

![CDF of the normalised Fermat cost](figures/fig1_cdf.png)

The closed form is not fitted: 400 000 draws from the model give mean 0.009803, median 0.004914,
99th percentile 0.048905, max 0.060488, against 0.009812 / 0.004915 / 0.048823 / 0.060660.
Drawing actual primes at 20, 24 and 28 bits (10 000 each, rejection sampling on `isprime`):

| bits | mean | median | 99% | max |
|---|---|---|---|---|
| 20 | 0.009800 | 0.005028 | 0.04870 | 0.05921 |
| 24 | 0.009973 | 0.005022 | 0.05001 | 0.05988 |
| 28 | 0.009754 | 0.004905 | 0.04858 | 0.05942 |

## 4 · The keygen correction

The model draws `p, q` uniformly from `[2^{b−1}, 2^b)` and stops there. Real key generation cannot:
the modulus must have exactly `2b` bits, i.e. `pq ≥ 2^{2b−1}`, i.e. `st ≥ √2`. That condition is
not automatic — it holds for 61.4% of the model's draws (`2 − 2 ln 2`), so 38.6% of the model's
semiprimes are one bit short and are not keys.

Conditioning on it changes the constant. On the region `st ≥ √2`, with joint density `4st`,

  `E[W | st ≥ √2] = (5 − 5√2 + 3 ln 2) / (3(1 − ln 2)) = 0.0090964…`,

so

> **Theorem 4.** For a modulus of exactly `2b` bits, `E[k*] ≈ √n / 109.93`, not `√n / 101.91`.

That is a **7.9% correction**, in the direction of *fewer* steps: requiring a large product
excludes the most unbalanced pairs, and those are the expensive ones.

Measured on real primes, rejecting until `n.bit_length() == 2b` (10 000 accepted each):
`1/108.4 ± 1.3` at `b = 20` and `1/109.5 ± 1.4` at `b = 24`, against the exact `1/109.93`.

The audit's own Monte Carlo cannot see this: it draws primes the way the model does, without the
bit-length condition, so it validates the model rather than its application. That is the general
hazard with a quoted constant — the simulation and the derivation can agree perfectly and both
answer a slightly different question than the one being asked.

## 5 · Cost is a function of the factor ratio

Theorem 1 with `ρ = q/p ≥ 1` reads `k*/√n = (√ρ−1)²/(2√ρ)`, monotone in `ρ`:

| `ρ = q/p` | 2 | 4 | 10 | 100 | 10⁴ | 10⁶ |
|---|---|---|---|---|---|---|
| `k*/√n` | 0.0607 | 0.25 | 0.739 | 4.05 | 49.0 | 499 |
| `√n / k*` | 16.5 | 4 | 1.35 | 0.25 | 0.02 | 0.002 |

So `101.91` is the `ρ ≤ 2` case — the balanced-factor regime the audit assumes, which is the
regime RSA keys live in. For a semiprime whose factors differ by a factor of `10⁴`, Fermat costs
`49√n`, not `√n/100`: the constant is not a property of semiprimes, it is a property of *balanced*
semiprimes. Stated this way the number becomes usable — it answers "how close must the primes be"
in one line.

## 6 · What this does not do

- **It does not change the conclusion.** For a 2048-bit modulus, `√n ≈ 1.8 × 10³⁰⁸`, so the mean
  is `1.6 × 10³⁰⁶` steps and the worst case `1.1 × 10³⁰⁷` — both astronomically beyond reach. The
  correction is to a quoted constant, not to the security claim.
- **It counts steps, not operations.** Each step is a squaring of a `2b`-bit number; the bit cost
  per step is not modelled, and it varies by a constant factor across the scan.
- **The model is uniform `b`-bit primes.** For semiprimes whose factors are not both `b` bits,
  §5 applies instead, and the cost is larger by the factor `ρ`.
- **The distribution is for the model, not for `n`.** Given a specific `n`, `k*` is a number, not
  a random variable; the law describes the ensemble.

## Reproducing

```bash
cd code
python3 law.py            # five experiments, ~3 s, writes ../results/results.json
python3 make_figure.py    # ../figures/fig1_cdf.png
```

Seeded (`MASTER_SEED = 20261202`). No cryptographic library: primality is `sympy.isprime`, and
every count uses `math.isqrt` on exact integers.

## Files

```
code/law.py          the five experiments
code/make_figure.py  the CDF figure
results/results.json raw output
figures/fig1_cdf.png theory against 20 000 random 24-bit primes
```

The two theorems are `fermat_steps_eq_floor` and `fermat_zero_steps_iff` in
[`../rsa_formal/RSAFormal/Lemmas.lean`](../rsa_formal/RSAFormal/Lemmas.lean).
