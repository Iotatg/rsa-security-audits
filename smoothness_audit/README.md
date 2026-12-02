# Where the Heuristics Bend

A quantitative audit of four assumptions behind RSA security estimates: smoothness
probabilities, Fermat's method, lattice reduction, and batch GCD.

The note does not attack RSA and does not propose a speed-up. It takes four numbers that
security estimates quietly rely on, writes them down with explicit constants, and tests each
against computation. Three hold. Two needed revision, and both revisions are recorded rather
than silently applied.

## Deliverables

| File | Contents |
|---|---|
| `Heuristics_Audit.pdf` | The note, 14 pages, A4 |
| `note.html` | Same content, self-contained web version (figures inlined) |
| `results/results.json` | Every measured value, raw |
| `figures/*.png` | Three figures |

## Reproducing

```bash
cd code
python3 experiments.py     # regenerates results/results.json (~30 s, one core)
python3 make_figures.py    # regenerates the three figures
python3 build_note.py --pdf  # rebuilds note.html and Heuristics_Audit.pdf
```

Dependencies: `numpy`, `fpylll`, `sympy`, and Chromium (for HTML→PDF). Everything else is
standard library.

`build_note.py` reads `results.json` and interpolates the values into the prose, so no number in
the document is typed by hand. If you change an experiment, the text follows.

## The four findings

1. **Smoothness.** Sieve values Q(x) are B-smooth at 0.19–0.59 of ρ(u) over u ∈ [3.05, 5.17];
   matched random integers of the same size sit at 0.72–0.73 of ρ(u). About a factor 2 of the
   deficit is specific to polynomial values, the rest is a finite-size effect common to all
   integers. `[EMPIRICAL]`

2. **Fermat.** The iteration count has a closed form, k\* = (p+q)/2 − ⌈√n⌉, exact on 493
   semiprimes with zero mismatches. Under uniformly random balanced primes,
   E[k\*] = (1+o(1))·√n/(51+36√2), i.e. √n/101.91, where 51+36√2 is exact. `[THEOREM]`
   `[PROPOSITION]`

3. **Coppersmith.** The determinant/LLL/Howgrave–Graham calculation predicts the empirical
   failure boundary of the small-root attack to within two bits at a 512-bit modulus: predicted
   120.9 / 138.8 / 145.5 bits, measured cliffs at 121–123 / 139–141 / 145–147.

4. **LLL.** On random dense bases the median root-Hermite factor is 1.007–1.011 against the
   worst-case guarantee 2^(1/4) = 1.189. At dimension 50 the gap compounds to roughly four orders
   of magnitude in the shortest-vector length.

## The correction

An earlier draft of Proposition 3 stated E[k\*] = √n/192. That was wrong.

The proof computed E[Δ²] = n/24 correctly, then wrote E[k\*] = E[Δ²]/(8√n), which treats 8√n as a
constant. It is not: √n = A·st is random and correlated with Δ² = A²(t−s)². Substituting
s = √(1+U), t = √(1+V) makes the integrand separable, k\*/√n = ½(t/s + s/t − 2), and gives

    E[k*/√n] = E[s]·E[1/s] − 1 = (4/3)(2√2−1)(√2−1) − 1 = (17−12√2)/3 = 0.0098124…

whose reciprocal is 3/(17−12√2) = 51+36√2 = 101.9117. The old constant was too large by a factor
1.88.

Checked three ways: the exact integral, a 400k-sample Monte Carlo of the model (1/102.1 ± 0.19),
and simulation with real primes at b = 20, 24, 28, 32 (1/102.9, 1/103.3, 1/102.2, 1/102.4, each
±0.9). Modelling the prime density 1/ln x instead of a flat U moves the constant to 1/102.5.

The error is item 5 in §8.4 of the note.

## Follow-up

[`../fermat_cost_law`](../fermat_cost_law) takes finding 2 further. It removes the `O(1)`, giving
`k* = ⌊(√q−√p)²/2⌋` exactly; it gives the whole distribution rather than the mean; and it shows
that the constant is **109.93**, not 101.91, once the modulus is conditioned to have exactly `2b`
bits — which is what key generation requires, and which the model above does not impose. The
101.91 is correct for the model as stated; the model is one condition short of the application.

## Scope

Every discrepancy found is a constant-factor discrepancy, and constant factors do not move a
twelve-order-of-magnitude security margin. They do move parameter tables, sieve-yield estimates,
and the practical boundaries of partial-key attacks. No claim here is about the security of any
deployed system.
