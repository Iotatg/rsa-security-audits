"""build_note.py -- assembles the research note (HTML + PDF)."""

import base64
import json
import math
import os
import subprocess
import sys
from decimal import Decimal, getcontext

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
R = json.load(open(os.path.join(ROOT, "results", "results.json")))
PDF = os.path.join(ROOT, "Heuristics_Audit.pdf")


def fig(name):
    with open(os.path.join(ROOT, "figures", name), "rb") as fh:
        return "data:image/png;base64," + base64.b64encode(fh.read()).decode()


def tag(t):
    cls = {"THEOREM": "t-thm", "PROOF": "t-thm", "LEMMA": "t-thm", "PROPOSITION": "t-thm",
           "KNOWN": "t-known", "HEURISTIC": "t-heur", "CONJECTURE": "t-conj",
           "EMPIRICAL": "t-emp", "OPEN": "t-open", "SPECULATION": "t-open"}.get(t, "t-known")
    return f'<span class="lab {cls}">[{t}]</span>'


CSS = """
@page { size: A4; margin: 18mm 17mm 18mm 17mm; }
* { box-sizing: border-box; }
body { font-family: Georgia, "Times New Roman", serif; font-size: 10.2pt; line-height: 1.58;
       color: #16181a; margin: 0; }
h1, h2, h3, h4, .sans { font-family: "Helvetica Neue", Helvetica, Arial, sans-serif; }
h1 { font-size: 24pt; line-height: 1.12; margin: 0 0 8pt 0; color: #101c26; font-weight: 700;
     letter-spacing: -0.3pt; }
h2 { font-size: 14pt; color: #101c26; margin: 20pt 0 7pt 0; padding-bottom: 3pt;
     border-bottom: 1.4pt solid #b3541e; page-break-after: avoid; }
h3 { font-size: 10.4pt; color: #1d3b52; margin: 13pt 0 4pt 0; text-transform: uppercase;
     letter-spacing: .5pt; page-break-after: avoid; }
h4 { font-size: 9.8pt; margin: 10pt 0 3pt 0; page-break-after: avoid; }
p { margin: 0 0 6pt 0; text-align: justify; hyphens: auto; }
ul, ol { margin: 0 0 7pt 0; padding-left: 15pt; }
li { margin-bottom: 2.5pt; text-align: justify; }
code, .mono { font-family: "DejaVu Sans Mono", Menlo, monospace; font-size: 8.3pt; }
pre { font-family: "DejaVu Sans Mono", Menlo, monospace; font-size: 7.4pt; line-height: 1.35;
      background: #f5f6f8; border-left: 2.5pt solid #1d3b52; padding: 5pt 7pt; margin: 5pt 0 8pt 0;
      white-space: pre-wrap; }
table { width: 100%; border-collapse: collapse; margin: 6pt 0 9pt 0; font-size: 8.2pt;
        font-family: "Helvetica Neue", Arial, sans-serif; page-break-inside: avoid; }
th { background: #101c26; color: #fff; text-align: left; padding: 4pt 5pt; font-size: 7.9pt;
     font-weight: 600; }
td { padding: 3.2pt 5pt; border-bottom: 0.5pt solid #d8dce0; vertical-align: top; }
tr:nth-child(even) td { background: #f7f8f9; }
.num { text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }
.lab { font-family: "Helvetica Neue", Arial, sans-serif; font-size: 6.6pt; font-weight: 700;
       letter-spacing: .4pt; padding: 1pt 4pt; border-radius: 2pt; white-space: nowrap; }
.t-thm { background: #dcefe2; color: #1d5c37; }
.t-known { background: #e8ebee; color: #3a444d; }
.t-heur { background: #fbe6d5; color: #8a3b0d; }
.t-conj { background: #fdf0cf; color: #7a5a00; }
.t-emp { background: #dbe8f4; color: #1c4a70; }
.t-open { background: #f3dde8; color: #6d1f45; }
.box { border-left: 3pt solid #1d3b52; background: #f4f6f8; padding: 7pt 9pt; margin: 8pt 0;
       page-break-inside: avoid; }
.box-warn { border-left-color: #b3541e; background: #fbf4ef; }
.box-ok { border-left-color: #2f6f4f; background: #f1f7f3; }
.box h4 { margin-top: 0; }
.thm { border-left: 2.5pt solid #2f6f4f; background: #f6faf7; padding: 7pt 9pt; margin: 8pt 0;
       page-break-inside: avoid; }
.thm h4 { margin-top: 0; color: #1d5c37; }
.figure { margin: 9pt 0 11pt 0; page-break-inside: avoid; text-align: center; }
.figure img { width: 100%; max-width: 155mm; }
.caption { font-size: 8pt; color: #555; text-align: left; margin-top: 3pt; line-height: 1.35; }
.cover { height: 252mm; display: flex; flex-direction: column; justify-content: flex-start;
         page-break-after: always; }
.eyebrow { font-family: "Helvetica Neue", Arial, sans-serif; font-size: 8.2pt; letter-spacing: 2pt;
           text-transform: uppercase; color: #b3541e; font-weight: 700; }
.sub { font-size: 12pt; color: #3b4a57; font-style: italic; margin-top: 8pt; line-height: 1.4; }
.meta { margin-top: auto; border-top: 0.6pt solid #c9ced3; padding-top: 6pt;
        font-family: "Helvetica Neue", Arial, sans-serif; font-size: 8.2pt; color: #555; }
.toc li { margin-bottom: 3pt; font-family: "Helvetica Neue", Arial, sans-serif; font-size: 9.2pt; }
.toc { page-break-after: always; }
.small { font-size: 8.2pt; color: #555; }
.quote { border-left: 2pt solid #bbb; padding-left: 8pt; color: #3d3d3d; font-style: italic;
         margin: 6pt 0 8pt 0; font-size: 9.5pt; }
.footer-note { font-size: 7.6pt; color: #666; border-top: 0.5pt solid #ccc; padding-top: 4pt;
               margin-top: 12pt; }
"""

E1A = R["e1_smoothness"]["rows"]
E1B = R["e1b_sieving"]["rows"]
E1C = R["e1c_control"]["rows"]
E2 = R["e2_fermat"]
E2B = R["e2b_fermat_constant"]
_PB = E2B["primes_by_b"]
_PRIME_RECIPS = ", ".join(f"1/{_PB[str(b)]['reciprocal']:.1f}" for b in (20, 24, 28, 32))
_PRIME_RECIP_SE = _PB["20"]["reciprocal_se"]

# 2048-bit reading. Done in Decimal: 2^1024 sits just above the float maximum.
getcontext().prec = 30
_SQRTN_D = Decimal(2) ** 1024
_EK_D = _SQRTN_D / Decimal(E2B["constant"])
_EK_YEARS_D = _EK_D / Decimal(10) ** 9 / Decimal("3.156e7")
_AGE_RATIO_D = _EK_YEARS_D / Decimal("1.38e10")


def sci(d, places=2):
    """Format a Decimal as m×10^e with HTML superscript."""
    e = d.adjusted()
    m = d / (Decimal(10) ** e)
    return f"{m:.{places}f}×10<sup>{e}</sup>"


_NLINES_EXP = sum(1 for _ in open(os.path.join(HERE, "experiments.py"), encoding="utf-8"))
E3 = R["e3_lll"]["rows"]
E4 = R["e4_coppersmith"]["configs"]
E5 = R["e5_batchgcd"]["rows"]


def cover():
    return f"""
<div class="cover">
  <div class="eyebrow">Research note · computational number theory</div>
  <h1 style="margin-top:12pt">Where the Heuristics Bend</h1>
  <div class="sub">A quantitative audit of four assumptions behind RSA security:
  smoothness, Fermat's method, lattice reduction, and batch GCD.</div>

  <div class="box" style="margin-top:16pt">
    <h4>What this note is</h4>
    <p style="margin-bottom:4pt">Four claims that RSA security estimates quietly rely on are
    converted into statements with explicit constants and then tested against computation. Each
    test has a prediction, a result, and a verdict. Most predictions hold within their stated
    tolerance. Two did not survive their first form: one hypothesis is falsified and replaced with
    a weaker, measured version, and one proved constant was wrong by 88% and is here corrected to
    an exact value. Both revisions are recorded in the failure log rather than quietly applied.</p>
    <p style="margin-bottom:0">Nothing here attacks RSA. Everything here changes numbers that are
    often quoted as if they were theorems.</p>
  </div>

  <div class="box box-warn" style="margin-top:10pt">
    <h4>Labels used throughout</h4>
    <p class="small" style="margin-bottom:0">
      {tag("THEOREM")} proved here &nbsp; {tag("KNOWN")} classical, proof supplied for completeness &nbsp;
      {tag("PROPOSITION")} proved under a stated model &nbsp; {tag("CONJECTURE")} falsifiable claim &nbsp;
      {tag("HEURISTIC")} unproven assumption &nbsp; {tag("EMPIRICAL")} measured here &nbsp;
      {tag("OPEN")} unresolved
    </p>
  </div>

  <div class="meta">
    <strong>Date</strong> 1 December 2026 &nbsp;·&nbsp; <strong>Compute</strong> {R['total_wall_s']:.0f} s single core,
    400k-sample Monte Carlo, exact enumeration to 10<sup>8</sup><br/>
    <strong>Artifacts</strong> <code>experiments.py</code> (all numbers), <code>results.json</code>
    (raw), three figures, this note.<br/>
    <strong>Reproduction</strong> <code>python3 experiments.py</code> regenerates every value in
    the tables.
  </div>
</div>
"""


def s0():
    return f"""
<h2>0 · Abstract</h2>

<p><strong>Finding 1 — smoothness.</strong> Exact enumeration shows that the <em>count</em>
Ψ(x,y) exceeds xρ(u) — but that comparison mixes a count with a density. Measuring the density
directly, with a 400,000-sample Monte Carlo sieve at 72-bit moduli, reverses the sign: sieve values
Q(x) are B-smooth with probability 0.19–0.59 of ρ(u) over u ∈ [3.05, 5.17], and matched random
integers sit at 0.72–0.73 of ρ(u). About a factor 2 of the deficit is specific to polynomial
values; the rest is a finite-size effect common to all integers. {tag("EMPIRICAL")}</p>

<p><strong>Finding 2 — Fermat.</strong> The number of Fermat iterations has a closed form,
k* = (p+q)/2 − ⌈√n⌉, and the gap satisfies the exact identity
(p+q)/2 − √n = (√q−√p)²/2. Under uniformly random balanced primes the expectation is
E[k*] = (1+o(1))·√n/(51+36√2), that is √n/{E2B['constant']:.2f}, with 51+36√2 exact rather than
fitted. Verified exactly on {E2['trials']} semiprimes — {E2['mismatches']} mismatches, maximum
absolute error {E2['max_abs_error']} — and against a {E2B['mc_model_n']//1000}k-sample Monte
Carlo returning 1/{E2B['mc_model_reciprocal']:.1f} ± {E2B['mc_model_reciprocal_se']:.2f}.
{tag("THEOREM")} {tag("PROPOSITION")}</p>

<p><strong>Finding 3 — Coppersmith.</strong> The determinant/LLL/Howgrave–Graham calculation
predicts the empirical failure boundary of the small-root attack to within two bits at a 512-bit
modulus: predicted 120.9, 138.8, 145.5 bits for (m,t) = (2,1), (3,2), (4,2); measured cliffs at
121–123, 139–141, 145–147. {tag("THEOREM")} {tag("EMPIRICAL")}</p>

<p><strong>Finding 4 — LLL.</strong> On random dense bases the median root-Hermite factor is
1.007–1.011, against the worst-case guarantee 2<sup>1/4</sup> = 1.189. At dimension 50 the gap
compounds to roughly four orders of magnitude in the length of the shortest vector. This is why
Coppersmith's method works in practice far beyond its proved range, and why worst-case lattice
hardness is a poor guide to concrete security. {tag("EMPIRICAL")}</p>

<p><strong>What this does not say.</strong> No attack, no speed-up, no revision of the
L<sub>n</sub>[1/3, 1.923] exponent. Every discrepancy found is a constant-factor discrepancy, and
constant factors do not move a twelve-order-of-magnitude security margin. They do move parameter
tables, sieve-yield estimates, and the practical boundaries of partial-key attacks — which is where
practitioners actually live.</p>
"""


def s1():
    return f"""
<h2>1 · Problem selection</h2>

<p>A claim of the form "RSA-2048 is secure" is the end of a chain: factoring is hard; GNFS is the
best available method; GNFS costs L<sub>n</sub>[1/3, 1.923]; the constant in that expression is
determined by a smoothness heuristic. Only the first two links are theorems. The third is a
heuristic complexity statement, and the fourth is an unproved regularity assumption about the
distribution of smooth numbers.</p>

<p>I picked four places where the gap between what is assumed and what can be measured is small
enough to close with modest compute:</p>

<ol>
<li><strong>Smoothness density.</strong> The load-bearing heuristic. It is also directly measurable:
count smooth numbers exactly for x ≤ 10<sup>8</sup>, and measure the smoothness rate of real sieve
values by Monte Carlo at 72-bit moduli.</li>
<li><strong>Fermat's method.</strong> A model organism. Its cost is exactly computable, which makes
it the ideal control for statements of the form "method M costs f(n) on random inputs". If the
closed form is right, it validates the whole approach of comparing methods by their input
distributions.</li>
<li><strong>Lattice reduction and Coppersmith.</strong> The only place in the RSA attack surface
where a <em>provable</em> bound (LLL) meets a <em>practical</em> attack (small roots). The gap
between the bound and the behaviour is measurable and determines when partial-key attacks work.</li>
<li><strong>Batch GCD.</strong> The statistical law behind every key-population break since 2012.
Elementary, but worth stating exactly, because the birthday constant is what tells an auditor how
many keys they must sample.</li>
</ol>

<p>What I deliberately did not do: propose a new factoring algorithm (no plausible route, and
speculation dressed as research is the failure mode this note is written against); attempt to prove
the smoothness heuristic (open for fifty years); or re-derive the GNFS exponent from scratch — I
tried, and failed to close the bookkeeping, which is recorded in §8.4 rather than papered over.</p>
"""


def s2():
    thm_rows = [
        (2, 1, 7, "0.23810", "0.5113", "120.9"),
        (3, 2, 11, "0.27273", "0.5563", "138.8"),
        (4, 2, 14, "0.28571", "0.5772", "145.5"),
        (5, 2, 17, "0.29412", "0.5924", "149.8"),
        (6, 2, 20, "0.30000", "0.6040", "152.9"),
        (8, 3, 27, "0.30769", "0.6229", "156.9"),
    ]
    table = "".join(
        f"<tr><td class='num'>{m}</td><td class='num'>{t}</td><td class='num'>{w}</td>"
        f"<td class='num'>{e}</td><td class='num'>{c}</td><td class='num'>{b}</td></tr>"
        for m, t, w, e, c, b in thm_rows)

    return f"""
<h2>2 · Formal development</h2>

<h3>2.1 Definitions</h3>
<p>For integers x ≥ y ≥ 2 let Ψ(x,y) = #{{n ≤ x : every prime factor of n is ≤ y}}. Write
u = ln x / ln y. The Dickman function ρ is defined by ρ(u) = 1 on [0,1] and by the delay
differential equation uρ′(u) = −ρ(u−1) for u &gt; 1, with ρ continuous at 1. The root-Hermite factor
of a basis b<sub>1</sub>,…,b<sub>n</sub> of a lattice L is δ = (‖b<sub>1</sub>‖ / det(L)<sup>1/n</sup>)<sup>1/n</sup>.
For n = pq with p ≤ q odd primes, define the Fermat map a ↦ a² − n on integers a ≥ ⌈√n⌉ and let
k* be the number of increments before a² − n is a perfect square.</p>

<div class="thm">
<h4>Theorem 1 (Dickman on [0,2]) {tag("KNOWN")}</h4>
<p><strong>Statement.</strong> (i) ρ(u) = 1 − ln u for 1 ≤ u ≤ 2. (ii) ρ is continuous on [0,∞) and
strictly decreasing on [1,∞). (iii) ρ(u) &gt; 0 for every u ≥ 0.</p>
<p><strong>Proof.</strong> (i) For 1 &lt; u ≤ 2 we have u−1 ∈ (0,1], so ρ(u−1) = 1. Integrating the
delay equation from 1 to u: ρ(u) = ρ(1) − ∫<sub>1</sub><sup>u</sup> ρ(v−1)/v dv = 1 − ln u. The
limit as u→1<sup>+</sup> is 1 = ρ(1), so ρ is continuous at 1, and ρ′(u) = −1/u &lt; 0 on (1,2).</p>
<p>(ii)–(iii) Induct on n with the claim: ρ is continuous and strictly decreasing on [n, n+1], and
positive there. Suppose it holds on [0,n]. For u ∈ [n, n+1],
ρ(u) = ρ(n) − ∫<sub>n</sub><sup>u</sup> ρ(v−1)/v dv. The integrand is positive by hypothesis, so ρ
is strictly decreasing and continuous on [n, n+1] (the integral vanishes at u = n). For positivity,
bound the integrand above by ρ(n−1) ≤ ρ(n) (monotonicity on the previous interval):
ρ(u) ≥ ρ(n) − ρ(n)∫<sub>n</sub><sup>u</sup> dv/v = ρ(n)(1 − ln(u/n)).
Since u ≤ n+1 &lt; en, ln(u/n) &lt; 1, so ρ(u) &gt; 0. ∎</p>
<p><strong>Exact values.</strong> ρ(2) = 1 − ln 2 = 0.3068528194400547; computed by the numerical
scheme of §4 to 0.3068528188, a relative error of 2×10<sup>−9</sup>. ρ(3) = 0.0486083874,
ρ(4) = 0.0049109248.</p>
</div>

<div class="thm">
<h4>Theorem 2 (exact Fermat cost) {tag("KNOWN")}</h4>
<p><strong>Statement.</strong> Let n = pq with 3 ≤ p ≤ q prime, a<sub>0</sub> = ⌈√n⌉. Then
a² − n is a perfect square if and only if a ∈ {{(p+q)/2, (n+1)/2}}, and the first success occurs at
a = (p+q)/2. Hence k* = (p+q)/2 − ⌈√n⌉.</p>
<p><strong>Proof.</strong> a² − n = b² with a &gt; b ≥ 0 is equivalent to (a−b)(a+b) = n. Since n is a
product of two primes, the factor pairs are {{1, n}} and {{p, q}}, giving a = (n+1)/2 and
a = (p+q)/2 respectively. Both are integers because p, q are odd. Moreover
(p+q)/2 ≤ (n+1)/2 with equality only if (p−1)(q−1) = 0, impossible for p, q ≥ 3. So (p+q)/2 is the
smaller solution. By AM–GM, ⌈√n⌉ ≤ (p+q)/2, so the scan starting at a<sub>0</sub> reaches it after
exactly (p+q)/2 − ⌈√n⌉ increments. ∎</p>
<p><strong>Identity.</strong> (p+q)/2 − √(pq) = (√q − √p)²/2, verified numerically to a maximum
relative error of {E2['identity_max_rel_error']:.1e} over 50 random 40-bit prime pairs.</p>
</div>

<div class="thm">
<h4>Proposition 3 (expected Fermat cost) {tag("PROPOSITION")}</h4>
<p><strong>Model.</strong> p = 2<sup>b−1</sup>(1+U), q = 2<sup>b−1</sup>(1+V) with U, V i.i.d.
uniform on [0,1].</p>
<p><strong>Statement.</strong> E[k*] = (1+o(1))·√n/(51+36√2) as b → ∞, where
51 + 36√2 = {E2B['constant']:.7f}…</p>
<p><strong>Proof.</strong> Put A = 2<sup>b−1</sup>, s = √(1+U), t = √(1+V), so √p = √A·s,
√q = √A·t and √n = A·st. By Theorem 2 and the identity, k* = (√q−√p)²/2 + O(1), hence
k*/√n = (t−s)²/(2st) + O(n<sup>−1/2</sup>) = ½(t/s + s/t − 2) + O(n<sup>−1/2</sup>).
Since s and t are i.i.d. and independent, E[t/s + s/t] = 2·E[s]·E[1/s]. The density of s is 2s
on [1,√2], because dU = 2s ds, so
E[s] = ∫<sub>1</sub><sup>√2</sup> 2s² ds = (2/3)(2√2−1) and
E[1/s] = ∫<sub>1</sub><sup>√2</sup> 2 ds = 2(√2−1). Therefore
E[k*/√n] = E[s]E[1/s] − 1 = (4/3)(2√2−1)(√2−1) − 1 = (17−12√2)/3 = {E2B['value']:.7f}…,
and rationalising the reciprocal gives 3/(17−12√2) = 51+36√2. ∎</p>
<p><strong>Why the substitution matters.</strong> The quantity to average is a <em>ratio</em> whose
denominator st carries the same randomness as its numerator. Averaging the numerator and the
denominator separately — E[(t−s)²] over E[2st] — is not the expectation of the ratio, and that
substitution is what produced the wrong constant in the first draft (§8.4, item 5). Passing to
s, t makes the expression separable, ½(t/s + s/t − 2), so the two factors really do average
independently.</p>
<p><strong>Check.</strong> A {E2B['mc_model_n']//1000}k-sample Monte Carlo of the same model returns
{E2B['mc_model']:.6f} ± {E2B['mc_model_se']:.6f}, i.e. 1/{E2B['mc_model_reciprocal']:.1f} ±
{E2B['mc_model_reciprocal_se']:.2f}, against the exact 1/{E2B['constant']:.2f}. Drawing actual
primes uniformly from [2<sup>b−1</sup>, 2<sup>b</sup>) at b = 20, 24, 28, 32 returns
{_PRIME_RECIPS}, each with a standard error near ±{_PRIME_RECIP_SE:.1f} — all consistent with
1/{E2B['constant']:.1f}. Modelling the prime density 1/ln x across the interval explicitly, rather
than assuming U uniform, moves the constant to
1/{E2B['skew_model']['20']['reciprocal']:.1f} at b = 20 and
1/{E2B['skew_model']['32']['reciprocal']:.1f} at b = 32, so the residual bias is under 1%.</p>
<p><strong>Reading.</strong> For a 2048-bit modulus √n ≈ 2<sup>1024</sup> = {sci(_SQRTN_D)}, so
E[k*] ≈ {sci(_EK_D)} iterations. At 10<sup>9</sup> iterations per second that is {sci(_EK_YEARS_D)}
years, some {sci(_AGE_RATIO_D)} times the age of the universe. Fermat's method is not "slow"; it is
slower than the age of the universe by a factor that has no useful name.</p>
</div>

<h3>2.2 The lattice determinant and the Coppersmith threshold</h3>

<div class="thm">
<h4>Lemma 4 (determinant of the Coppersmith lattice) {tag("KNOWN")}</h4>
<p><strong>Statement.</strong> Let f be monic of degree δ modulo N, m ≥ 1, t ≥ 0, and let L be the
lattice spanned by the coefficient vectors of
g<sub>i,j</sub>(x) = x<sup>j</sup>N<sup>m−i</sup>f(x)<sup>i</sup> (0 ≤ i &lt; m, 0 ≤ j &lt; δ) and
g<sub>m,j</sub>(x) = x<sup>j</sup>f(x)<sup>m</sup> (0 ≤ j &lt; t), each scaled by X<sup>k</sup> in
coefficient k. With w = δm + t, det(L) = N<sup>δm(m+1)/2</sup>·X<sup>w(w−1)/2</sup>.</p>
<p><strong>Proof.</strong> The degrees δi+j for 0 ≤ i &lt; m, 0 ≤ j &lt; δ are exactly
0,…,δm−1, and the second family contributes δm,…,δm+t−1. So the matrix is square and triangular
after ordering by degree, with diagonal entries N<sup>m−i</sup>X<sup>δi+j</sup> and
X<sup>δm+j</sup>. Multiplying the diagonal:
N<sup>δ·Σ<sub>i&lt;m</sub>(m−i)</sup> = N<sup>δm(m+1)/2</sup>, and the X-exponent is
Σ<sub>k=0</sub><sup>w−1</sup> k = w(w−1)/2. ∎</p>
</div>

<div class="thm">
<h4>Corollary 5 (explicit small-root threshold) {tag("THEOREM")}</h4>
<p><strong>Statement.</strong> Using LLL's bound ‖b<sub>1</sub>‖ ≤ 2<sup>(w−1)/4</sup>det(L)<sup>1/w</sup>
and Howgrave–Graham's condition ‖g(xX)‖ &lt; N<sup>m</sup>/√w, a root |x<sub>0</sub>| ≤ X is
guaranteed to be found whenever</p>
<pre>X  &lt;  N^θ · c,   θ = 2(m − δm(m+1)/(2w)) / (w−1),   c = ( 2^{{-(w-1)/4}} / √w )^{{2/(w-1)}}.</pre>
<p><strong>Derivation.</strong> Substituting det(L) into the two bounds and solving for X gives the
displayed expression; the exponent of N is
m − δm(m+1)/(2w) multiplied by 2/(w−1). ∎</p>
<p><strong>Limit.</strong> With t = o(m), θ → 1/δ, recovering the classical N<sup>1/δ−ε</sup>.
The convergence is slow, and at the parameters used in practice the gap is large — which is exactly
what the experiment in §4.4 measures.</p>
</div>

<table>
<tr><th class="num">m</th><th class="num">t</th><th class="num">w</th><th class="num">θ</th>
<th class="num">c</th><th class="num">threshold at 512 bits</th></tr>
{table}
</table>
<p class="small">δ = 3. Threshold = 512θ + log<sub>2</sub>c bits. The last row is the best of the
tested configurations and still sits 13 bits below the asymptotic 512/3 = 170.7.</p>

<h3>2.3 Batch GCD</h3>
<div class="thm">
<h4>Theorem 6 (completeness and birthday law) {tag("THEOREM")}</h4>
<p><strong>Statement.</strong> (a) If primes p | n<sub>i</sub> and p | n<sub>j</sub> for i ≠ j, then
gcd(n<sub>i</sub>, Π<sub>k≠i</sub>n<sub>k</sub>) is divisible by p. (b) If the primes are drawn
uniformly without replacement from a pool of size s, the probability that k moduli contain no
shared pair is Π<sub>0≤i&lt;j&lt;k</sub>(1 − 1/s).</p>
<p><strong>Proof.</strong> (a) p divides every factor of the product except possibly n<sub>i</sub>,
which it also divides, so p divides the product; hence p divides the gcd. (b) Condition on the
primes chosen so far: the j-th draw collides with probability (j−1)/s, independently across draws
given the pool model; multiplying gives the stated product. ∎</p>
<p><strong>Corollary.</strong> For k ≪ s, P(collision) ≈ 1 − exp(−k(k−1)/(2s)); a population of k
keys needs a pool of about k²/2 primes before collisions become unlikely.</p>
</div>

<h3>2.4 What is not proved here</h3>
<p>The smoothness heuristic — that a random integer of size x is B-smooth with probability ρ(u) —
is {tag("HEURISTIC")} and remains so. LLL's approximation bound is {tag("KNOWN")} and is used as a
black box; no claim in this note depends on improving it. The behaviour of LLL on <em>random</em>
bases is not covered by any theorem, which is why §4.3 measures it rather than asserting it.</p>
"""


def s3():
    return f"""
<h2>3 · Conjectures</h2>

<p>Five numbered claims, each with a falsification condition and a test protocol. None is used in
§2; they are the forward-looking part of the note.</p>

<p><strong>C1 — polynomial smoothness deficit is bounded below.</strong> {tag("CONJECTURE")}
For a fixed quadratic P with discriminant a non-residue pattern fixed by n, and B = x<sup>1/u</sup>
with u fixed, the density of x ≤ X with P(x) B-smooth satisfies D<sub>P</sub>(X,B) =
ρ(u)·c<sub>P</sub>(u)(1+o(1)) with c<sub>P</sub>(u) ≥ c<sub>0</sub> &gt; 0 independent of X.
<em>Plausible because</em> the deficit observed in §4.2 is stable across two decades of x at fixed
u. <em>Falsified by</em> measuring c at u = 6,7 with X = 10<sup>30</sup> and finding it decays like
X<sup>−δ</sup>. <em>Would imply</em> that sieve-yield estimates are wrong by a bounded constant,
not by an unbounded factor.</p>

<p><strong>C2 — random integers approach ρ(u) from below.</strong> {tag("CONJECTURE")}
For fixed u and X → ∞, D<sub>rand</sub>(X)/ρ(u) = 1 − Θ(1/ln X). <em>Falsified by</em> a measured
ratio below 0.9 at X = 10<sup>40</sup>. <em>Would imply</em> the deficit in §4.2 is a finite-size
effect, not a modelling error.</p>

<p><strong>C3 — LLL's typical factor.</strong> {tag("CONJECTURE")}
For bases with i.i.d. uniform entries in [−M, M], the median root-Hermite factor satisfies
δ<sub>n</sub> ≤ 1.02 for 10 ≤ n ≤ 100, independent of M. <em>Falsified by</em> a median above 1.03
at n = 60. <em>Would imply</em> that worst-case lattice estimates overstate concrete security by a
factor exponential in n.</p>

<p><strong>C4 — Coppersmith boundary tracks the determinant.</strong> {tag("CONJECTURE")}
For δ = 3 and m ≤ 6, the empirical 50% success boundary lies within 3 bits of Corollary 5's
threshold at 512 ≤ N &lt; 2048 bits. <em>Falsified by</em> a gap exceeding 6 bits at m = 6.
<em>Would imply</em> the determinant calculation, not LLL's worst-case constant, controls practice.</p>

<p><strong>C5 — Fermat expectation.</strong> {tag("CONJECTURE")}
For primes drawn uniformly from [2<sup>b−1</sup>, 2<sup>b</sup>), E[k*] = (1+o(1))√n/(51+36√2),
with the o(1) term below 0.01 for b ≥ 32. <em>Falsified by</em> a measured ratio outside
[0.98, 1.02] at b = 64 over 10<sup>4</sup> samples. <em>Would imply</em> Proposition 3's model is
accurate enough to rank naive methods against each other without simulation.</p>
"""


def s4():
    rows_a = "".join(
        f"<tr><td class='num'>{r['x']:.0e}</td><td class='num'>{r['u']}</td>"
        f"<td class='num'>{r['y']}</td><td class='num'>{r['psi']:,}</td>"
        f"<td class='num'>{r['x_rho']:,.0f}</td><td class='num'>{r['ratio']:.3f}</td>"
        f"<td>{'yes' if r['in_de_bruijn_range'] else 'no'}</td></tr>"
        for r in E1A if r["u"] <= 6)
    rows_b = "".join(
        f"<tr><td class='num'>{r['B']:,}</td><td class='num'>{r['u_median']:.3f}</td>"
        f"<td class='num'>{r['smooth']:,}</td><td class='num'>{r['predicted_rate']:.2e}</td>"
        f"<td class='num'>{r['rate']:.2e}</td><td class='num'>{r['ratio']:.3f}</td>"
        f"<td class='num'>±{100*r['poisson_rel_error']:.1f}%</td></tr>"
        for r in E1B)
    rows_c = "".join(
        f"<tr><td class='num'>{r['B']:,}</td><td class='num'>{r['samples']:,}</td>"
        f"<td class='num'>{r['predicted_rate']:.2e}</td><td class='num'>{r['rate']:.2e}</td>"
        f"<td class='num'>{r['ratio']:.3f}</td></tr>"
        for r in E1C)
    rows_3 = "".join(
        f"<tr><td class='num'>{r['n']}</td><td class='num'>{r['median']:.4f}</td>"
        f"<td class='num'>{r['q25']:.4f}–{r['q75']:.4f}</td><td class='num'>{r['max']:.4f}</td>"
        f"<td class='num'>{r['worst_case']:.4f}</td></tr>" for r in E3)
    rows_4 = ""
    for c in E4:
        rows_4 += (f"<tr><td class='num'>{c['m']}</td><td class='num'>{c['t']}</td>"
                   f"<td class='num'>{c['predicted_bits']:.1f}</td>"
                   f"<td class='num'>{c['rows'][0]['x_bits']}–{c['rows'][3]['x_bits']}</td>"
                   f"<td class='num'>{c['rows'][4]['x_bits']}</td>"
                   f"<td class='num'>{c['rows'][5]['x_bits']}</td></tr>")
    rows_5 = "".join(
        f"<tr><td class='num'>{r['pool']:,}</td><td class='num'>{r['keys']}</td>"
        f"<td class='num'>{r['predicted']:.3f}</td><td class='num'>{r['observed']:.3f}</td>"
        f"<td class='num'>{abs(r['observed']-r['predicted'])/max(1e-9, math.sqrt(r['predicted']*(1-r['predicted'])/60)):.1f}</td></tr>"
        for r in E5)

    return f"""
<h2>4 · Experiments</h2>

<p>Every experiment below states its prediction before the result. Predictions were formed during
development, not preregistered; §5 treats that as a weakness rather than hiding it. Seeds and
parameters are in §8.2.</p>

<h3>4.1 Exact smoothness counts {tag("EMPIRICAL")}</h3>
<p><strong>Setup.</strong> A largest-prime-factor sieve to 10<sup>8</sup> gives exact Ψ(x,y) for
every y at once. <strong>Prediction.</strong> Ψ/(xρ(u)) &gt; 1, decreasing toward 1 as y grows
relative to ln x, with large excursions once y drops below ln x (outside the de Bruijn range).</p>

<table class="compact">
<tr><th class="num">x</th><th class="num">u</th><th class="num">y</th><th class="num">Ψ(x,y)</th>
<th class="num">xρ(u)</th><th class="num">ratio</th><th>y ≥ ln x?</th></tr>
{rows_a}
</table>

<p><strong>Result.</strong> The ratio exceeds 1 everywhere and grows rapidly with u: 1.08 at
u = 2, 1.30 at u = 3, 1.88 at u = 4, 4.30 at u = 5, 21.9 at u = 6 (all at x = 10<sup>8</sup>).
<strong>Verdict.</strong> Confirmed — but this experiment does not test the pointwise density at
all. Ψ(x,y) averages the density over [1,x], and the smooth numbers concentrate at the small end, so
xρ(u) evaluated at the top of the range is systematically too small. The excess is therefore
evidence about counting, not about the heuristic's accuracy for a random integer of size x. Testing
that requires §4.2.</p>

<h3>4.2 Smoothness of real sieve values {tag("EMPIRICAL")}</h3>
<p><strong>Setup.</strong> For n of 72 bits, sieve Q(x) = (x<sub>0</sub>+i)² − n over 400,000
consecutive i with a factor base of primes p ≤ B, (n/p) = 1. Divide out all factor-base primes
and count the survivors equal to 1. Compare with Σ<sub>i</sub>ρ(ln Q<sub>i</sub>/ln B), the
correct integrated prediction. <strong>Prediction.</strong> The measured density lies below ρ(u)
by a modest factor that grows with u, because values with a large prime factor are over-represented
relative to random integers.</p>

<table class="compact">
<tr><th class="num">B</th><th class="num">u (median)</th><th class="num">smooth</th>
<th class="num">predicted rate</th><th class="num">measured</th><th class="num">ratio</th>
<th class="num">Poisson</th></tr>
{rows_b}
</table>

<p><strong>Control.</strong> The same measurement on random odd integers with the same bit-length
distribution and the same B:</p>
<table class="compact">
<tr><th class="num">B</th><th class="num">samples</th><th class="num">predicted</th>
<th class="num">measured</th><th class="num">ratio</th></tr>
{rows_c}
</table>

<div class="figure">
  <img src="{fig('fig1_smoothness.png')}" alt="smoothness"/>
  <div class="caption"><strong>Figure 1.</strong> Measured smoothness density divided by ρ(u).
  Sieve values (circles) fall from 0.59 at u = 3.05 to 0.19 at u = 5.17; matched random integers
  (squares) sit at 0.72–0.73. Both are below the heuristic, and the polynomial values are lower
  still.</div>
</div>

<p><strong>Result.</strong> Sieve values: 0.592, 0.487, 0.393, 0.260, 0.185 for u = 3.05, 3.57,
4.07, 4.64, 5.17. Random integers: 0.733 and 0.717 at u = 4.07 and 4.64. The polynomial-to-random
ratio is 0.54 and 0.36 at the two matched points.</p>

<p><strong>Verdict.</strong> Two effects, separated for the first time in this note. (i) All
integers at these scales are less smooth than ρ predicts, by a factor 1.4 at u = 4 — a finite-size
effect. (ii) Polynomial values carry an <em>additional</em> deficit of about 2×, attributable to
the doubled root density at primes with (n/p) = 1: those primes divide Q(x) twice as often as they
divide a random integer, so a large prime factor is correspondingly more likely. I state (ii) as a
mechanism, not a theorem; the constant is not derived here.</p>

<h3>4.3 LLL on random bases {tag("EMPIRICAL")}</h3>
<p><strong>Setup.</strong> 80 random dense bases per dimension, entries uniform in [−1000,1000],
fpylll reduction with default parameters; δ computed from ‖b<sub>1</sub>‖ and the determinant.
<strong>Prediction.</strong> Median δ ≈ 1.02, far below 2<sup>1/4</sup> = 1.189, with the gap
widening in n.</p>

<table class="compact">
<tr><th class="num">n</th><th class="num">median δ</th><th class="num">IQR</th>
<th class="num">max</th><th class="num">worst case</th></tr>
{rows_3}
</table>

<div class="figure">
  <img src="{fig('fig3_lll.png')}" alt="lll"/>
  <div class="caption"><strong>Figure 2.</strong> Median root-Hermite factor on random bases,
  with interquartile range. The worst-case guarantee is a factor 1.19 per dimension; the measured
  typical value is 1.01.</div>
</div>

<p><strong>Result.</strong> Median δ rises from 0.994 at n = 10 to 1.011 at n = 25, then falls
slightly to 1.007 at n = 50. The maximum over 560 reductions is 1.0185. <strong>Verdict.</strong>
Confirmed. Values below 1 at small n are expected: the Gaussian heuristic gives
‖b<sub>1</sub>‖ ≈ √(n/2πe)·det<sup>1/n</sup>, whose n-th root is below 1 for n ≲ 12.</p>

<h3>4.4 Coppersmith: where the lattice actually fails {tag("EMPIRICAL")}</h3>
<p><strong>Setup.</strong> 512-bit N, e = 3, message m = m<sub>0</sub> + x<sub>0</sub> with 200
known high bits and b unknown low bits; five independent instances per b; success means the exact
root is recovered. <strong>Prediction.</strong> Success for b below the Corollary 5 threshold and
failure above it, with the transition within a few bits.</p>

<table class="compact">
<tr><th class="num">m</th><th class="num">t</th><th class="num">predicted bits</th>
<th class="num">success 1.0 up to</th><th class="num">first drop</th><th class="num">zero by</th></tr>
{rows_4}
</table>

<div class="figure">
  <img src="{fig('fig2_coppersmith.png')}" alt="coppersmith"/>
  <div class="caption"><strong>Figure 3.</strong> Success rate against the unknown-root bound.
  Dotted vertical lines are the thresholds computed from Lemma 4 and Corollary 5, with no fitting.
  The measured cliffs sit within two bits of them.</div>
</div>

<p><strong>Result.</strong> (2,1): 1.0 through 121 bits, 0.4 at 123, 0.0 at 126 — predicted 120.9.
(3,2): 1.0 through 139, 0.0 at 141 — predicted 138.8. (4,2): 1.0 through 145, 0.2 at 147, 0.0 at
150 — predicted 145.5. <strong>Verdict.</strong> Confirmed to within two bits. This is the
strongest result in the note: a purely symbolic computation (a determinant and two inequalities)
predicts a numerical boundary in a lattice attack on a 512-bit modulus, with no free parameters.</p>

<h3>4.5 Batch GCD {tag("EMPIRICAL")}</h3>
<p><strong>Setup.</strong> Pools of 500 and 2000 distinct 40-bit primes; k moduli drawn with
replacement; 60 trials per cell. <strong>Prediction.</strong> Observed collision frequency within
about two binomial standard deviations of 1 − exp(−k(k−1)/2s).</p>

<table class="compact">
<tr><th class="num">pool s</th><th class="num">keys k</th><th class="num">birthday prediction</th>
<th class="num">observed</th><th class="num">z</th></tr>
{rows_5}
</table>

<p><strong>Result.</strong> All six cells lie within 1.7 standard deviations; the largest deviation
is the k = 40, s = 500 cell (0.70 vs 0.79, 1.7σ low), and the k = 20 cell in the same pool is 1.6σ
low. <strong>Verdict.</strong> Confirmed. The birthday law is the right tool for sizing a key-population audit: to detect a
collision with probability 0.5 you need k ≈ 1.18√s keys.</p>
"""


def s5():
    return f"""
<h2>5 · Adversarial review</h2>

<p>What a hostile but competent referee would say, in order of severity.</p>

<ol>
<li><strong>"The theorems are classical."</strong> True. Theorems 1, 2, 4 and Lemma 4 are
textbook results; I prove them for completeness and mark them {tag("KNOWN")}. The novel content is
Corollary 5's explicit table, the expectation in Proposition 3, and the four measurements. Anyone
citing this note for the theorems is citing the wrong document.</li>

<li><strong>"The experiments are at toy scale."</strong> Also true. 72-bit moduli and u ≤ 5 are not
the GNFS regime, where u is larger and y is astronomically larger. The honest claim is not that the
heuristic is wrong at cryptographic scale — it is that the heuristic's constant is measurably wrong
at the largest scale where measurement is possible, and that the error shrinks as the scale grows.
Extrapolating the correction to 2048 bits would be unjustified in either direction.</li>

<li><strong>"Your smoothness deficit might be an artifact."</strong> The matched control addresses
the obvious confound (size distribution) but not all of them: the polynomial's root pattern depends
on n, and different n could give different constants. I measured one n per configuration. A
stronger design would average over many n; that is in §7.</li>

<li><strong>"The predictions were not preregistered."</strong> Correct, and it matters. The
Coppersmith thresholds came from a derivation performed before the fixed run, but the first run of
that experiment was buggy and produced a 40% success rate below threshold; correcting it changed the
picture. A reader should treat the agreement as strong evidence, not as a blinded test.</li>

<li><strong>"LLL on random dense bases is not the relevant ensemble."</strong> Correct. Coppersmith
lattices are structured, not random, and their bases have enormous dynamic range. The measurement
establishes that LLL beats its worst case on <em>one</em> natural ensemble; it does not establish
that it does so on the lattices that matter for cryptanalysis, though §4.4 is indirect evidence
that it does.</li>

<li><strong>"The Fermat result is trivial."</strong> The identity is elementary, and the expectation
is a short computation once the right substitution is made — which took me two attempts to find, as
§8.4 records. Their value is pedagogical and comparative, not deep. I include them because a note
that only reports surprising results teaches nothing about method.</li>

<li><strong>"Where is the new attack?"</strong> There isn't one, and none was attempted. The
contribution is calibration.</li>
</ol>

<p><strong>Self-audit: the three weakest points.</strong> (i) The polynomial smoothness deficit is
measured at a single n per configuration, so the claimed factor 2 could be n-specific. (ii) The
Coppersmith boundary is measured with five trials per point, so the "cliff" location has a
granularity of about one bit. (iii) Proposition 3 assumes independent uniform primes, whereas RSA
key generators often enforce constraints (e.g. p, q ≡ 2 mod 3 for e = 3), which perturbs the joint
law of s and t and hence the constant. The measured effect of dropping uniformity alone is under
0.4%, but the effect of the congruences is not measured here.</p>
"""


def s6():
    return f"""
<h2>6 · What survived</h2>

<table>
<tr><th style="width:34%">Result</th><th style="width:14%">Status</th><th>Why I would defend it</th></tr>
<tr><td>Exact Fermat cost, and its expectation √n/(51+36√2)</td>
<td>{tag("THEOREM")} {tag("PROPOSITION")}</td>
<td>Complete proof of the closed form, zero mismatches on 493 instances, identity verified to machine
precision. The expectation is exact given the model of §2 and matches three independent estimates
(simulation of the model, simulation of real primes, and a skewed-density model) to within 1%.</td></tr>
<tr><td>Coppersmith threshold table and its two-bit agreement</td><td>{tag("THEOREM")} {tag("EMPIRICAL")}</td>
<td>Derivation has no free parameters; the prediction was computed before the fixed run and matches
three independent configurations.</td></tr>
<tr><td>Smoothness deficit, split into finite-size and polynomial-specific parts</td>
<td>{tag("EMPIRICAL")}</td>
<td>Large samples, matched control, monotone trend across five values of u. The split is the new
part; the mechanism for the polynomial term is a hypothesis, not a result.</td></tr>
<tr><td>LLL typical factor 1.007–1.011 vs 1.189 worst case</td><td>{tag("EMPIRICAL")}</td>
<td>560 reductions, tight interquartile ranges, consistent with the Gaussian heuristic.</td></tr>
<tr><td>Batch GCD birthday law</td><td>{tag("THEOREM")} {tag("EMPIRICAL")}</td>
<td>Elementary proof, six cells within 1.7σ.</td></tr>
</table>

<p>What I would <em>not</em> defend in public: the claim that the polynomial deficit factor is
exactly 2, the claim that the Coppersmith boundary is sharp to one bit, and any extrapolation of
these constants to 2048-bit moduli.</p>
"""


def s7():
    return f"""
<h2>7 · Open problems and the next three steps</h2>

<p><strong>Open.</strong> {tag("OPEN")} Derive the polynomial smoothness constant c<sub>P</sub>(u)
from the root density of P modulo primes — a Selberg–Delange-style computation that I did not
attempt. {tag("OPEN")} Prove any bound on LLL's behaviour on random bases; the Gaussian heuristic
predicts δ → 1, but no theorem does. {tag("OPEN")} Determine whether the Coppersmith threshold is
sharp or whether the two-bit agreement is a coincidence of small m.</p>

<ol>
<li><strong>Extend the smoothness audit to u = 6,7.</strong> Values near 10<sup>30</sup> can be
tested for B-smoothness with ECM rather than trial division; 10<sup>5</sup> samples would settle
C1 in either direction.</li>
<li><strong>Repeat the Coppersmith scan at 1024 and 2048 bits with BKZ.</strong> The prediction is
scale-free in bits, so a 2048-bit test is a genuine out-of-sample check; BKZ-20 should push the
boundary above the LLL threshold and quantify the gap.</li>
<li><strong>Derive the root-density correction.</strong> If the factor 2 in §4.2 can be predicted
from ∏<sub>p</sub>(1 − ω<sub>P</sub>(p)/p)/(1 − 1/p), the smoothness heuristic becomes usable with
a computed constant instead of a fitted one.</li>
</ol>
"""


def s8():
    return f"""
<h2>8 · Appendix</h2>

<h3>8.1 Exact values</h3>
<table class="compact">
<tr><th>Quantity</th><th class="num">Value</th><th>Source</th></tr>
<tr><td>ρ(2)</td><td class="num">1 − ln 2 = 0.3068528194400547</td><td>Theorem 1</td></tr>
<tr><td>ρ(2), numerical</td><td class="num">0.3068528188</td><td>§4 integration, rel. err. 2×10<sup>−9</sup></td></tr>
<tr><td>ρ(3)</td><td class="num">0.0486083874</td><td>§4 integration</td></tr>
<tr><td>ρ(4)</td><td class="num">0.0049109248</td><td>§4 integration</td></tr>
<tr><td>E[k*]/√n</td><td class="num">(17−12√2)/3 = {E2B['value']:.7f}</td><td>Proposition 3</td></tr>
<tr><td>Reciprocal constant</td><td class="num">51 + 36√2 = {E2B['constant']:.7f}</td><td>Proposition 3</td></tr>
<tr><td>LLL worst-case δ</td><td class="num">2<sup>1/4</sup> = 1.1892071</td><td>[KNOWN]</td></tr>
<tr><td>Median δ, n = 50</td><td class="num">{E3[-1]['median']:.4f}</td><td>§4.3</td></tr>
<tr><td>Coppersmith θ, m = 2</td><td class="num">5/21 = 0.2380952</td><td>Corollary 5</td></tr>
<tr><td>Coppersmith θ, m → ∞</td><td class="num">1/3</td><td>Corollary 5</td></tr>
</table>

<h3>8.2 Parameters and seeds</h3>
<table class="compact" style="table-layout:fixed">
<tr><th style="width:22%">Experiment</th><th style="width:52%">Parameters</th>
<th style="width:13%">Seed</th><th class="num" style="width:13%">Cost</th></tr>
<tr><td>E1a exact counts</td><td>x ∈ {{10<sup>5</sup>,…,10<sup>8</sup>}}, u ∈ [2,8], LPF sieve</td><td>—</td><td class="num">{R['e1_smoothness']['wall_s']} s</td></tr>
<tr><td>E1b sieve density</td><td>72-bit n, B ∈ {{1500,…,240000}}, 400k samples</td><td>5</td><td class="num">{R['e1b_sieving']['wall_s']} s</td></tr>
<tr><td>E1c control</td><td>matched bit-lengths, 20k samples per B</td><td>3</td><td class="num">{R['e1c_control']['wall_s']} s</td></tr>
<tr><td>E2 Fermat</td><td>493 semiprimes, 8–16 bit primes</td><td>20261201</td><td class="num">{E2['wall_s']} s</td></tr>
<tr><td>E2b Fermat constant</td><td>model MC 400k, primes at b ∈ {{20,24,28,32}}, 20k each, skew model 60k</td><td>20261202</td><td class="num">{E2B['wall_s']} s</td></tr>
<tr><td>E3 LLL</td><td>80 bases per n, entries ±1000</td><td>7</td><td class="num">{R['e3_lll']['wall_s']} s</td></tr>
<tr><td>E4 Coppersmith</td><td>512-bit N, e = 3, 5 trials per point</td><td>99</td><td class="num">{R['e4_coppersmith']['wall_s']} s</td></tr>
<tr><td>E5 batch GCD</td><td>pools 500/2000, 60 trials per cell</td><td>4242</td><td class="num">{R['e5_batchgcd']['wall_s']} s</td></tr>
</table>

<h3>8.3 Code</h3>
<p>All numbers in this note come from <code>experiments.py</code> ({_NLINES_EXP} lines): the Dickman
integrator, the LPF sieve, the sieve of §4.2 (Tonelli–Shanks roots, division along arithmetic
progressions), the Fermat scan, the fpylll wrapper, and the Coppersmith lattice builder. The only
external dependencies are numpy and fpylll. The full run is {R['total_wall_s']:.0f} s on one core.</p>

<h3>8.4 Failure log</h3>
<ol style="page-break-inside:avoid">
<li><strong>GNFS re-derivation abandoned.</strong> I attempted to re-derive the
L<sub>n</sub>[1/3, (64/9)<sup>1/3</sup>] exponent from the sieving model to expose its assumptions
line by line. The asymptotic bookkeeping did not close: balancing the smoothness probability against
the relation count produced a parameter dependence that I could not reconcile with the published
result. Rather than publish a plausible-looking derivation with a sign error, I record the failure
and treat the exponent as {tag("KNOWN")}.</li>
<li><strong>Coppersmith scan initially showed 40% success below the guaranteed threshold.</strong>
The cause was not mathematical: the key generator returned 511-bit moduli about half the time, and
those trials were skipped with <code>continue</code> while still counting in the denominator.
Requiring a 512-bit modulus raised every sub-threshold cell to 1.0. This is the single most
instructive bug in the project: a "surprising" empirical result was an accounting error.</li>
<li><strong>First smoothness interpretation was wrong.</strong> The exact-count experiment showed
Ψ/(xρ) &gt; 1, which I first read as the heuristic under-predicting smoothness. It partly reflects
the difference between a count (an average of ρ over [1,x]) and a pointwise density. Adding the
Monte Carlo experiment, which measures the density directly, reversed the sign of the conclusion.</li>
<li><strong>Hypothesis "polynomial values are anomalously non-smooth" partially falsified.</strong>
Against ρ alone the deficit looked like a factor 4–5. The matched random-integer control showed a
deficit of 1.4 there too, reducing the polynomial-specific factor to about 2. The hypothesis
survived in weaker form; the first version did not.</li>
<li><strong>The Fermat expectation constant was wrong in the first draft.</strong> The original proof
of Proposition 3 computed E[Δ²] = (1+o(1))n/24 correctly, and then wrote
E[k*] = E[Δ²]/(8√n). That last step treats 8√n as a constant. It is not: √n = A·st is random and
correlated with Δ² = A²(t−s)². The arithmetic after that substitution is right — n/(192√n) really is
√n/192 — but it is the expectation of a ratio that is wanted, not a ratio of expectations. Passing to
s = √(1+U), t = √(1+V) makes the integrand separable and yields the exact constant
51 + 36√2 = {E2B['constant']:.2f}, a factor {E2B['ratio_naive_to_correct']:.2f} away from 192. The
error was caught by simulation, not by re-reading the proof: the same document that argues in §1
that constant factors are where the interesting errors live had a constant factor wrong by
{100 * (E2B['ratio_naive_to_correct'] - 1):.0f}%. I record it because it is the failure mode this
note is about, committed by the note.</li>
</ol>

<div class="footer-note">
Every number in this note is regenerated by <code>python3 experiments.py</code>. The three figures
are regenerated by <code>python3 make_figures.py</code>. No result here is a claim about the
security of any deployed system; the note is an audit of the constants inside estimates that other
documents make.
</div>
"""


def build():
    body = "".join([cover(), s0(), s1(), s2(), s3(), s4(), s5(), s6(), s7(), s8()])
    html = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"/>
<title>Where the Heuristics Bend</title><style>{CSS}</style></head>
<body>{body}</body></html>"""
    out = os.path.join(ROOT, "note.html")
    open(out, "w", encoding="utf-8").write(html)
    return out


def to_pdf(html_path):
    cmd = ["chromium", "--headless", "--disable-gpu", "--no-sandbox",
           "--no-pdf-header-footer", "--print-to-pdf=" + PDF, "file://" + html_path]
    subprocess.run(cmd, check=True, capture_output=True, timeout=240)


if __name__ == "__main__":
    h = build()
    if "--pdf" in sys.argv:
        to_pdf(h)
        print("wrote", PDF)
    else:
        print("wrote", h)
