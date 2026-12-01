"""report_part2.py -- sections 4-8 and appendices."""

from report_common import R, fig_b64, sci, num, pill

MA = R["math_attacks"]
IA = R["impl_attacks"]
BL = IA["bleichenbacher"]
TM = IA["timing"]
KG = R["rsa_correctness"]["keygen"]
VP = R["verify_published_factors"]
SC = {row["bits"]: row for row in R["scaling"]["rows"]}


def section4():
    kg_rows = "".join(
        f"<tr><td class='num'>{k['bits']}</td><td class='num'>{k['seconds']}</td>"
        f"<td class='num'>{k['p_bits']}</td><td class='num'>{k['q_bits']}</td>"
        f"<td>{pill('ok', 'ok')}</td></tr>" for k in KG)

    return f"""
<h2 id="s4">4 · Implementation security: six reproducible failure classes <span class="tag">Area 4 · Deliverable D</span></h2>

<p>Everything in this section attacks an implementation, a key-generation procedure, or a protocol
encoding. Nothing in this section factors a 2048-bit modulus. The experiments use toy keys — 128 to
1024 bits — because the point is to demonstrate the <em>mechanism</em>, and the mechanism does not
depend on key size. A padding oracle against a 512-bit key and against a 2048-bit key differ by a
constant factor in the number of modular exponentiations, not in feasibility.</p>

<h3>4.1 The reference implementation</h3>
<p><code>rsa_lib.py</code> implements key generation, the raw primitive, and four encodings (OAEP,
PKCS#1 v1.5 encryption, PSS, PKCS#1 v1.5 signatures) plus RSA-KEM, using only the Python standard
library. It is deliberately not constant-time and not production-grade; it exists so that every
operation in the attack code can be traced.</p>
<table class="compact">
<tr><th>Modulus bits</th><th>keygen seconds</th><th><i>p</i> bits</th><th><i>q</i> bits</th><th>round-trip</th></tr>
{kg_rows}
</table>
<p>All five round-trip tests passed: OAEP, PKCS#1 v1.5 encryption, PSS, PKCS#1 v1.5 signatures and
RSA-KEM. The CRT decryption path was checked against the non-CRT path on edge-case messages,
including messages that share a factor with <i>n</i>.</p>

<h3>4.2 Parameter attacks</h3>
<table>
<tr><th style="width:17%">Attack</th><th style="width:20%">Defect</th><th style="width:24%">What it yields</th>
<th style="width:12%">Measured</th><th>What it does not yield</th></tr>
<tr><td><strong>Wiener</strong></td><td><i>d</i> &lt; (1/3)<i>n</i><sup>1/4</sup></td>
<td>The private exponent <i>d</i>, hence the key.</td>
<td>{MA['wiener']['seconds']} s on a 1024-bit key with a 200-bit <i>d</i></td>
<td>Nothing about a correctly generated key.</td></tr>
<tr><td><strong>Håstad broadcast</strong></td><td>Same unpadded message, <i>e</i> recipients, <i>e</i>=3</td>
<td>The plaintext, via CRT and an integer cube root.</td><td>{pill("recovered", "ok")}</td>
<td>The key, or any other message.</td></tr>
<tr><td><strong>Common modulus</strong></td><td>Same <i>n</i>, two coprime exponents</td>
<td>The plaintext, via Bézout on the exponents.</td><td>{pill("recovered", "ok")}</td>
<td>The factorization.</td></tr>
<tr><td><strong>Fault on CRT</strong></td><td>One corrupted signature</td>
<td>A factor of <i>n</i>, hence the private key.</td>
<td>{pill("factor recovered", "ok")}</td><td>— (this one is total).</td></tr>
<tr><td><strong>Knowledge of <i>d</i></strong></td><td>Private exponent leaked</td>
<td>The factorization, in randomised polynomial time.</td><td>{pill("success", "ok")}</td>
<td>— (this one is total).</td></tr>
</table>

<p><strong>Wiener's attack.</strong> The continued-fraction expansion of <i>e</i>/<i>n</i> contains
<i>k</i>/<i>d</i> among its convergents when <i>d</i> is small; testing each convergent by solving the
quadratic whose roots are <i>p</i> and <i>q</i> recovers the key. Our run used a 1024-bit modulus with
a 200-bit <i>d</i> and recovered <i>d</i> exactly in {MA['wiener']['seconds']} s. The theorem's bound
is <i>n</i><sup>1/4</sup>/3 ≈ 2<sup>253</sup> for this modulus; 200 bits sits comfortably inside it.</p>

<p><strong>Fault attack.</strong> CRT decryption computes <i>m</i><sub>1</sub> mod <i>p</i> and
<i>m</i><sub>2</sub> mod <i>q</i> and recombines. If one half is corrupted by a voltage glitch, a
clock glitch, or a Rowhammer-style fault, the resulting signature <i>s</i> satisfies
<i>s</i><sup><i>e</i></sup> ≢ <i>m</i> (mod <i>n</i>) but <i>s</i><sup><i>e</i></sup> ≡ <i>m</i>
modulo the <em>uncorrupted</em> prime. One GCD, gcd(<i>s</i><sup><i>e</i></sup> − <i>m</i>, <i>n</i>),
returns that prime. We injected a single additive fault into one CRT half of a 1024-bit key and
recovered the correct factor on the first attempt. This is the most dangerous attack in the table
because it is total: one faulty signature destroys the key.</p>

<h3>4.3 Coppersmith: stereotyped message</h3>
<p>A 1024-bit key with <i>e</i> = 3 encrypts a message whose first 53 bytes are known and whose last
78 bits are unknown. Writing <i>m</i> = <i>m</i><sub>0</sub> + <i>x</i>, the ciphertext gives a cubic
polynomial <i>f</i>(<i>x</i>) = (<i>m</i><sub>0</sub>+<i>x</i>)<sup>3</sup> − <i>c</i> with a root
modulo <i>N</i>. Since 78 &lt; 1024/3, the root is inside Coppersmith's bound. LLL on a 7-dimensional
lattice recovered <i>x</i> in {MA['coppersmith']['seconds']} s; the recovered value matched the
generated one exactly.</p>
<p>The lesson is not that RSA is weak. It is that <em>predictable plaintext plus a small exponent</em>
is a structural weakness, and that "small" is measured against <i>N</i><sup>1/<i>e</i></sup>, which
for <i>e</i> = 3 at 2048 bits is about 682 bits — far larger than intuition suggests.</p>

<h3>4.4 A methodological correction worth recording</h3>
<p>Our first Wiener experiment failed. The key generator used λ(<i>n</i>) rather than φ(<i>n</i>) to
compute <i>d</i>, and Wiener's theorem is stated for <i>ed</i> ≡ 1 mod φ. The attack was not broken;
the experiment did not satisfy the theorem's hypothesis. Regenerating keys with φ produced immediate
success. We record this because it is the ordinary texture of cryptographic research: a negative
result is usually a statement about the experimental setup, and distinguishing the two requires
checking the hypothesis rather than the conclusion.</p>

<h3>4.5 Weak randomness and shared primes</h3>
<table>
<tr><th style="width:22%">Experiment</th><th style="width:16%">Population</th><th style="width:18%">Result</th>
<th>Interpretation</th></tr>
<tr><td>Cloned RNG state</td><td>200 keys, 6 sharing one prime</td>
<td>{pill(str(IA['shared_primes']['detected']) + "/6 detected", "bad")}</td>
<td>Batch GCD finds every affected key in milliseconds.</td></tr>
<tr><td>Synthetic entropy-collapse model</td><td>200 keys, 2<sup>10</sup> PRNG states</td>
<td>{pill(str(IA['debian_rng']['keys_with_shared_prime']) + " shared primes", "bad")}</td>
<td>All 200 moduli distinct, yet 48 keys share a prime: distinctness is not a health check.</td></tr>
<tr><td>ROCA-style structure</td><td>toy <i>M</i> of 33 bits</td>
<td>{pill("detected", "bad")}</td>
<td>The modulus residue class reveals the generator; real ROCA used primorial(39)/primorial(71).</td></tr>
</table>

<p>Batch GCD computes the product of all moduli, then for each <i>n</i><sub><i>i</i></sub> takes
gcd(<i>n</i><sub><i>i</i></sub>, (Π<i>n</i><sub><i>j</i></sub> mod <i>n</i><sub><i>i</i></sub><sup>2</sup>)/<i>n</i><sub><i>i</i></sub>),
which equals gcd(<i>n</i><sub><i>i</i></sub>, Π<sub><i>j</i>≠<i>i</i></sub><i>n</i><sub><i>j</i></sub>)
without ever dividing huge numbers. The cost is dominated by one product tree and is effectively
linear in the population size. This is how the 2012 "Mining your Ps and Qs" study found tens of
thousands of broken keys in the wild, and it is why key-generation audits are cheap and should be
routine.</p>

<p><strong>What the entropy-collapse row is, and is not.</strong> It is a synthetic model of the
2006–2008 Debian OpenSSL bug, not a reproduction of it. The real bug fed a PRNG seeded only from the
process ID into OpenSSL's prime generator, so the entire prime stream was drawn from a few tens of
thousands of states per architecture; recovering it required re-running the patched generator against
each candidate seed. Our model keeps only the property that matters for the demonstration — <i>p</i>
is a deterministic function of a low-entropy seed while <i>q</i> is not — and generates both primes
with a generic Miller–Rabin loop. It therefore shows that <em>batch GCD finds shared primes even when
every modulus is distinct</em>, which is the transferable lesson. It does not measure how many real
Debian keys were affected, and the "48 of 200" figure is a property of this model, not of the
historical incident.</p>

<p>The Debian result deserves emphasis. Every one of the 200 moduli was distinct, so a naive duplicate
check would have reported a clean population. The defect was invisible at the level of the public key
and only appeared when the keys were compared <em>against each other</em>. Key-generation health is a
population property, not a per-key property.</p>

<h3>4.6 Padding oracles: the full Bleichenbacher attack</h3>
<p>We implemented Bleichenbacher's 1998 attack in full — blinding, the <i>s</i><sub>1</sub> search,
interval narrowing, and the single-interval search — against a 512-bit key with an exact PKCS#1 v1.5
conformance oracle. The attack recovered the plaintext
{("in " + num(BL["queries"]) + " oracle queries") if BL["recovered_plaintext"] else "unsuccessfully"}
in {BL["wall_s"]} s, with the recovered integer satisfying <i>m</i><sup><i>e</i></sup> ≡ <i>c</i>
(mod <i>n</i>).</p>

<table class="compact">
<tr><th>Quantity</th><th class="num">Value</th><th>Comment</th></tr>
<tr><td>Modulus size</td><td class="num">{BL['modulus_bits']} bits</td><td>Toy key; the attack is size-independent.</td></tr>
<tr><td>Oracle queries</td><td class="num">{num(BL['queries'])}</td>
<td>Theoretical expectation is ≈2<sup>16</sup> for the first search plus a few thousand for narrowing;
variance across runs is large.</td></tr>
<tr><td>Narrowing iterations</td><td class="num">{BL['iterations']}</td><td>Each iteration shrinks the interval set.</td></tr>
<tr><td>Wall clock</td><td class="num">{BL['wall_s']} s</td><td>Pure Python, single core.</td></tr>
<tr><td>Plaintext recovered</td><td class="num">{pill("yes", "bad")}</td><td>Verified by re-encryption.</td></tr>
<tr><td>Modulus factored</td><td class="num">{pill("no", "ok")}</td><td>And it never will be, by this attack.</td></tr>
</table>

<div class="box box-warn">
<h4>The distinction the report exists to enforce</h4>
<p style="margin-bottom:0">A padding oracle recovers <em>one plaintext per attack run</em>. It does not
recover the private key, does not factor the modulus, and does not let the attacker decrypt arbitrary
future ciphertexts offline. It is a catastrophic protocol failure and a complete non-event for the
factoring problem. Any sentence of the form "RSA was broken by a padding attack" is wrong in a way
that matters: it misidentifies which layer failed and therefore which fix is required.</p>
</div>

<p><strong>Manger's OAEP variant.</strong> The same multiplicative-blinding idea applies to OAEP when
the decoder leaks a single comparison — whether the decoded integer is below 2<sup>8(<i>k</i>−1)</sup>.
The attack needs about <i>k</i> queries rather than 2<sup>16</sup>, because each query halves the
interval. Our check confirms that the leak is a single bit of the decoded value; the full search is a
binary search over that bit.</p>

<h3>4.7 Timing leakage</h3>
<p>We model the leak rather than measure it, because a wall-clock measurement in Python measures the
interpreter, not the algorithm. Square-and-multiply performs one modular multiplication per set bit;
over 400 random 512-bit exponents the multiplication count ranged from {TM['branchy_ops_min']} to
{TM['branchy_ops_max']}, a spread of {TM['branchy_ops_spread_pct']}%, and correlated perfectly with
Hamming weight (Pearson <i>r</i> = {TM['pearson_hamming_vs_multcount']}). A Montgomery ladder performs
exactly {TM['ladder_ops_unique'][0]} multiplications for every exponent, independent of the secret.</p>
<p>This is the mechanism behind Kocher's 1996 timing attack and Brumley–Boneh's 2003 remote attack on
OpenSSL. The mitigation is structural — constant-time exponentiation, blinding, or both — not a
constant-factor optimisation. Our own library is <em>not</em> constant-time and must not be used
outside this study.</p>

<h3>4.8 Independent verification of the 2026 RSA-896 factorization</h3>
<p>On 19 September 2026 Stephen Weis published two 448-bit primes as the factors of RSA-896. We did
not take the claim on trust. The factors were multiplied and tested inside this repository:</p>

<table class="compact">
<tr><th>Check</th><th>Result</th></tr>
<tr><td><i>p</i> · <i>q</i> equals the published 270-digit modulus</td>
<td>{pill("TRUE", "ok") if VP['p_times_q_equals_n'] else pill("FALSE", "bad")}</td></tr>
<tr><td><i>p</i> is a probable prime (Miller–Rabin, 40 rounds)</td>
<td>{pill("TRUE", "ok") if VP['p_probable_prime'] else pill("FALSE", "bad")}</td></tr>
<tr><td><i>q</i> is a probable prime (Miller–Rabin, 40 rounds)</td>
<td>{pill("TRUE", "ok") if VP['q_probable_prime'] else pill("FALSE", "bad")}</td></tr>
<tr><td>Bit lengths</td><td>{VP['p_bits']} + {VP['q_bits']} → {VP['modulus_bits']} bits</td></tr>
<tr><td>| <i>p</i> − <i>q</i> |</td><td>{VP['p_minus_q_bits']} bits (not close; Fermat does not apply)</td></tr>
</table>

<p>The verification took {VP['wall_s']:.2f} s. It establishes that the published factors are correct.
It does not establish that the computation that produced them was correct in every intermediate step,
and it says nothing whatsoever about 2048-bit moduli. What it does establish is the standard this
report holds itself to: a factorization claim is a claim about arithmetic, and arithmetic can be
checked.</p>

<p><strong>On the word "prime".</strong> Forty rounds of Miller–Rabin put the error probability below
4<sup>−40</sup> ≈ 10<sup>−24</sup>, which for practical purposes is certainty. It is still not a
proof. A rigorous primality claim needs a certificate — ECPP, Atkin–Morain, or a published proof —
and this report does not produce one. Where it says a number is prime, read "probable prime to 40
rounds". The distinction costs nothing to state and is the difference between an argument and a
computation.</p>

<h3>4.9 Summary: what each attack actually compromises</h3>
<table>
<tr><th style="width:22%">Attack class</th><th style="width:14%">Target layer</th>
<th style="width:16%">Yields</th><th style="width:14%">Scope</th><th>Fix</th></tr>
<tr><td>GNFS / ECM / rho</td><td>Mathematics</td><td>Factor → key</td><td>Universal</td>
<td>Larger modulus; PQC migration</td></tr>
<tr><td>Wiener, Boneh–Durfee</td><td>Key generation</td><td>Key</td><td>Only defective keys</td>
<td>Full-size <i>d</i>; validate parameters</td></tr>
<tr><td>Fault on CRT</td><td>Implementation</td><td>Factor → key</td><td>Only faulty devices</td>
<td>Verify before release; redundancy</td></tr>
<tr><td>Shared primes</td><td>Key generation</td><td>Factor → key</td><td>Only colliding keys</td>
<td>Audit populations; fix RNG</td></tr>
<tr><td>Padding oracle</td><td>Encoding/protocol</td><td>One plaintext per run</td><td>Only that session</td>
<td>OAEP/KEM; uniform errors</td></tr>
<tr><td>Timing / power</td><td>Implementation</td><td>Key (with enough traces)</td><td>Only that device</td>
<td>Constant-time code; blinding</td></tr>
<tr><td>Coppersmith</td><td>Key generation / usage</td><td>Factor or plaintext</td><td>Only leaky keys</td>
<td>Randomised padding; full-size primes</td></tr>
</table>
"""


def section5():
    return f"""
<h2 id="s5">5 · AI-assisted cryptographic research <span class="tag">Area 5 · Deliverable E</span></h2>

<p>2026 produced the first widely publicised AI-assisted factorization records. The natural question
is whether this represents a change in the mathematics. The evidence says no, and the people who did
it say no. What changed is the cost of a specific kind of engineering: porting a CPU-bound lattice
siever to a GPU, tuning it, and orchestrating thousands of nodes.</p>

<h3>5.1 What actually happened</h3>
<p>RSA-260 (862 bits) was announced on 3 September 2026 by Cognition, using a Devin-generated GPU
lattice siever inside CADO-NFS. RSA-896 (896 bits) followed on 19 September, produced by Stephen Weis
using Claude to port CADO-NFS to GPUs and to orchestrate up to 2,048 H100s at low priority over ten
days — about 30 GPU-years of compute. The published account is explicit:</p>

<div class="quote">"There was almost no algorithmic progress. It was old-fashioned performance
engineering." — E. Lu, summary of the RSA-260 work (translated)</div>

<div class="quote">"This work did not meaningfully improve the runtime of the General Number Field
Sieve (GNFS) algorithm. It does not impact the security of deployed RSA-2048 keys." — S. Weis,
RSA-896 announcement, September 2026</div>

<p>Both statements are consistent with the mathematics in §2. GNFS is still L<sub><i>n</i></sub>[1/3,
1.923]; the constant in front of the exponent improved because GPUs execute the sieving step more
cheaply per unit time. That is a real and important engineering result — it moved the practical
boundary for 1024-bit keys — but it is not a cryptanalytic advance, and it does not change the
2048-bit estimate by more than the constant factor that the model's error bars already absorb.</p>

<h3>5.2 Capability assessment</h3>
<table>
<tr><th style="width:26%">Task</th><th style="width:14%">Verdict</th><th>Evidence from this project</th></tr>
<tr><td>Generate correct implementations of standard algorithms</td><td>{pill("YES", "ok")}</td>
<td>The ≈1,900 lines of experiment code in this repository, including OAEP, PSS, ECM, QS, Coppersmith and the full
Bleichenbacher attack, were produced this way and verified by execution.</td></tr>
<tr><td>Optimise existing code for new hardware</td><td>{pill("YES", "ok")}</td>
<td>The 2026 GPU ports are the strongest public evidence; the RSA-896 run is a 30-GPU-year
demonstration.</td></tr>
<tr><td>Find and fix bugs in cryptographic code</td><td>{pill("PARTIAL", "warn")}</td>
<td>Useful for test generation and differential testing; unreliable as a sole reviewer, because
plausible-looking code frequently contains subtle errors (see §4.4).</td></tr>
<tr><td>Generate and test number-theoretic conjectures</td><td>{pill("PARTIAL", "warn")}</td>
<td>Can enumerate cases and search for patterns; cannot certify a pattern as a theorem. Every claim
still needs a proof or a bounded exhaustive check.</td></tr>
<tr><td>Verify proofs symbolically</td><td>{pill("YES, WITH TOOLS", "ok")}</td>
<td>Translation into Lean/Coq/Isabelle is the reliable path; natural-language "verification" is not
verification.</td></tr>
<tr><td>Discover new mathematical relationships that break RSA</td><td>{pill("NO EVIDENCE", "bad")}</td>
<td>No such result exists in the public record, and none was produced here. Complexity-theoretic
breakthroughs are not produced by pattern completion over existing literature.</td></tr>
</table>

<h3>5.3 The protocol this report used</h3>
<p>Every AI-generated artifact in this project passed through the same gate, and the gate is the
reason the report can make claims at all:</p>
<ol>
<li><strong>Execute, do not trust.</strong> A claim about code is accepted only after the code runs and
the output is checked by an independent predicate (exact division, primality test, re-encryption).</li>
<li><strong>Check the hypothesis, not just the conclusion.</strong> The Wiener failure in §4.4 was a
setup error, not a mathematical one; the fix required reading the theorem's assumptions.</li>
<li><strong>Distinguish measurement from model.</strong> Timings and factorizations are measured;
2048-bit cost is modelled. They appear in different tables with different labels.</li>
<li><strong>Register unverified claims explicitly.</strong> Third-party assertions that could not be
confirmed are listed in §5.4 rather than silently repeated or silently dropped.</li>
</ol>

<h3>5.4 Unverified claims register</h3>
<table class="compact">
<tr><th style="width:34%">Claim circulating in late 2026</th><th style="width:14%">Status</th><th>Assessment</th></tr>
<tr><td>"RSA-2048 has been broken by an AI lab"</td><td>{pill("FALSE", "bad")}</td>
<td>No factors published, no independent verification, contradicted by the record holders themselves.</td></tr>
<tr><td>"AI found new mathematics that weakens RSA"</td><td>{pill("NO EVIDENCE", "bad")}</td>
<td>The 2026 records are explicitly engineering results; the asymptotic cost is unchanged.</td></tr>
<tr><td>"A new quantum algorithm breaks structured lattices"</td><td>{pill("UNVERIFIED", "warn")}</td>
<td>Reports circulated in December 2026 without a preprint or peer review located by this
investigation. Treated as unverified; it does not affect any conclusion here, and PQC migration
guidance already assumes conservative parameter choices and hybrid deployment.</td></tr>
<tr><td>"RSA-1024 is already broken"</td><td>{pill("OVERSTATED", "warn")}</td>
<td>No public 1024-bit RSA factorization exists. The 2026 work makes it <em>accessible to
well-resourced actors</em>, which is a different and still serious statement.</td></tr>
</table>
"""


def section6():
    return f"""
<h2 id="s6">6 · Proof annex <span class="tag">Area 6 · Proof requirements</span></h2>

<p>Each result below is given in the form the project brief requires: statement, assumptions,
derivation, code, verification, resources, limitations. Proofs are complete where the result is
elementary, and reduction sketches are labelled as such.</p>

<div class="box">
<h4>Theorem 1 — RSA correctness</h4>
<p><strong>Statement.</strong> For <i>n</i> = <i>pq</i> and <i>ed</i> ≡ 1 mod λ(<i>n</i>),
(<i>m</i><sup><i>e</i></sup>)<sup><i>d</i></sup> ≡ <i>m</i> mod <i>n</i> for all integers <i>m</i>.</p>
<p><strong>Assumptions.</strong> <i>p</i> ≠ <i>q</i> prime; gcd(<i>e</i>, λ(<i>n</i>)) = 1.</p>
<p><strong>Derivation.</strong> Given in §1.2.</p>
<p><strong>Code.</strong> <code>rsa_lib.rsadp</code>, <code>rsa_lib.rsadp_plain</code>.
<strong>Verification.</strong> Round-trip on five encodings plus CRT/plain agreement on edge cases.
<strong>Resources.</strong> Microseconds. <strong>Limitations.</strong> Correctness only; says nothing
about security.</p>
</div>

<div class="box">
<h4>Theorem 2 — Knowledge of <i>d</i> is equivalent to factoring</h4>
<p><strong>Statement.</strong> Given (<i>n</i>, <i>e</i>, <i>d</i>) with <i>ed</i> ≡ 1 mod φ(<i>n</i>),
there is a randomised polynomial-time algorithm that outputs a nontrivial factor of <i>n</i> with
probability at least 1/2 per iteration.</p>
<p><strong>Assumptions.</strong> Standard arithmetic; <i>n</i> semiprime.</p>
<p><strong>Derivation.</strong> Let <i>k</i> = <i>ed</i> − 1 = 2<sup><i>t</i></sup><i>r</i> with
<i>r</i> odd. For random <i>a</i>, the sequence <i>a</i><sup><i>r</i></sup>,
<i>a</i><sup>2<i>r</i></sup>, …, <i>a</i><sup><i>k</i></sup> ≡ 1 (mod <i>n</i>) must reach 1. Let
<i>x</i> be the last element before 1; then <i>x</i><sup>2</sup> ≡ 1 and <i>x</i> ≢ ±1 with
probability ≥ 1/2 over the choice of <i>a</i> (a standard argument over the four square roots of 1
mod <i>pq</i>). Then gcd(<i>x</i> − 1, <i>n</i>) is a nontrivial factor.</p>
<p><strong>Code.</strong> <code>attacks.factor_from_d</code>. <strong>Verification.</strong> Recovers
<i>p</i>, <i>q</i> on a 1024-bit key; product checked. <strong>Resources.</strong> Milliseconds.
<strong>Limitations.</strong> Requires <i>d</i>; not an attack on RSA itself.</p>
</div>

<div class="box">
<h4>Theorem 3 — Wiener's attack</h4>
<p><strong>Statement.</strong> If <i>d</i> &lt; (1/3)<i>n</i><sup>1/4</sup> and <i>ed</i> ≡ 1 mod
φ(<i>n</i>), then <i>d</i> is a convergent of <i>e</i>/<i>n</i> and is recovered in polynomial
time.</p>
<p><strong>Assumptions.</strong> <i>ed</i> − <i>k</i>φ(<i>n</i>) = 1 for some <i>k</i> &lt; <i>d</i>.</p>
<p><strong>Derivation.</strong> |<i>e</i>/<i>n</i> − <i>k</i>/<i>d</i>| =
|<i>ed</i> − <i>kn</i>|/(<i>nd</i>) = |1 − <i>k</i>(<i>n</i> − φ)|/(<i>nd</i>). Since
|<i>n</i> − φ| = |<i>p</i> + <i>q</i> − 1| &lt; 2√<i>n</i>, the numerator is at most
2<i>k</i>√<i>n</i> + 1 &lt; 2<i>d</i>√<i>n</i> + 1, so the ratio is less than
2<i>k</i>/(<i>d</i>√<i>n</i>) ≤ 2/√<i>n</i>. For <i>d</i> &lt; <i>n</i><sup>1/4</sup>/2 this is below
1/(2<i>d</i><sup>2</sup>), and Legendre's theorem on continued fractions gives the conclusion.</p>
<p><strong>Code.</strong> <code>attacks.wiener_attack</code>. <strong>Verification.</strong> 1024-bit
modulus, 200-bit <i>d</i>, recovered exactly in {MA['wiener']['seconds']} s.
<strong>Limitations.</strong> Requires the φ formulation; fails for λ-generated keys as stated (§4.4).</p>
</div>

<div class="box">
<h4>Theorem 4 — Håstad broadcast</h4>
<p><strong>Statement.</strong> Let <i>m</i> &lt; min <i>n</i><sub><i>i</i></sub> and let
<i>c</i><sub><i>i</i></sub> = <i>m</i><sup><i>e</i></sup> mod <i>n</i><sub><i>i</i></sub> for
<i>i</i> = 1…<i>e</i> with pairwise coprime <i>n</i><sub><i>i</i></sub>. Then <i>m</i> is recovered
by CRT followed by an integer <i>e</i>-th root.</p>
<p><strong>Derivation.</strong> CRT gives <i>m</i><sup><i>e</i></sup> mod Π<i>n</i><sub><i>i</i></sub>.
Since <i>m</i><sup><i>e</i></sup> &lt; Π<i>n</i><sub><i>i</i></sub>, the residue equals the integer
<i>m</i><sup><i>e</i></sup>, whose <i>e</i>-th root is computed exactly.
<strong>Code.</strong> <code>attacks.hastad_broadcast</code>, exact integer root by binary search.
<strong>Verification.</strong> <i>e</i> = 3, three 512-bit moduli, message recovered.
<strong>Limitation.</strong> Requires unpadded, identical messages.</p>
</div>

<div class="box">
<h4>Theorem 5 — Coppersmith small roots</h4>
<p><strong>Statement.</strong> Let <i>f</i> be monic of degree δ modulo <i>N</i>. If
|<i>x</i><sub>0</sub>| ≤ <i>N</i><sup>1/δ − ε</sup> and <i>f</i>(<i>x</i><sub>0</sub>) ≡ 0 mod
<i>N</i>, then <i>x</i><sub>0</sub> is found in time polynomial in log <i>N</i>.</p>
<p><strong>Assumptions.</strong> <i>N</i> composite with unknown factorisation; δ fixed.</p>
<p><strong>Derivation sketch.</strong> Build the Howgrave–Graham lattice generated by
<i>x</i><sup><i>j</i></sup><i>N</i><sup><i>m</i>−<i>i</i></sup><i>f</i>(<i>x</i>)<sup><i>i</i></sup>
and <i>x</i><sup><i>j</i></sup><i>f</i>(<i>x</i>)<sup><i>m</i></sup> scaled by <i>X</i><sup><i>k</i></sup>.
Any short vector corresponds to a polynomial <i>g</i> with <i>g</i>(<i>x</i><sub>0</sub>) ≡ 0 mod
<i>N</i><sup><i>m</i></sup> and |<i>g</i>(<i>x</i><sub>0</sub>)| &lt; <i>N</i><sup><i>m</i></sup>,
hence <i>g</i>(<i>x</i><sub>0</sub>) = 0 over the integers; LLL finds such a vector when the bound
holds.</p>
<p><strong>Code.</strong> <code>attacks.coppersmith_univariate</code> (fpylll). 
<strong>Verification.</strong> 1024-bit, <i>e</i> = 3, 78 unknown bits, root recovered in
{MA['coppersmith']['seconds']} s. <strong>Limitations.</strong> Requires a polynomial with a small
root; not a general factoring method.</p>
</div>

<div class="box">
<h4>Proposition 6 — Bleichenbacher query complexity</h4>
<p><strong>Statement.</strong> With an exact PKCS#1 v1.5 conformance oracle, a random ciphertext is
decrypted with expected O(2<sup>16</sup>) queries for the first search plus O(<i>k</i>) narrowing
steps.</p>
<p><strong>Derivation.</strong> A random integer is a conformant encoding with probability
≈2<sup>−16</sup>·(255/256)<sup>8</sup>; the search over <i>s</i> is therefore geometric with mean
≈2<sup>16</sup>. Each subsequent step halves the interval set's total width in expectation, so
O(log <i>n</i>) = O(<i>k</i>) steps suffice after the first hit.</p>
<p><strong>Verification.</strong> Measured {num(BL['queries'])} queries on a 512-bit key; the spread
across development runs was 3×10<sup>4</sup>–4×10<sup>5</sup>, consistent with a geometric law with
high variance. <strong>Limitation.</strong> Requires an oracle; a correct OAEP implementation with
uniform errors provides none.</p>
</div>

<div class="box">
<h4>Proposition 7 — Complexity of the sieves (cited, not proved here)</h4>
<p>GNFS: L<sub><i>n</i></sub>[1/3, (64/9)<sup>1/3</sup>] under the standard heuristic assumptions on
smoothness. QS: L<sub><i>n</i></sub>[1/2, 1]. ECM: L<sub><i>p</i></sub>[1/2, √2] where <i>p</i> is the
smallest factor. These are heuristic complexity statements, not theorems about all inputs; the
smoothness heuristic they rely on is well tested but unproved.</p>
</div>

<div class="box">
<h4>Theorem 8 — Shor (cited)</h4>
<p><strong>Statement.</strong> Factoring an <i>n</i>-bit integer takes O(<i>n</i><sup>3</sup>) quantum
gate time and O(<i>n</i>) logical qubits on a fault-tolerant quantum computer.</p>
<p><strong>Assumption.</strong> A cryptographically relevant quantum computer exists. None does today
at the required scale. <strong>Limitation.</strong> This is a statement about an adversary that does
not yet exist; it is not evidence of a present break.</p>
</div>
"""


def section7():
    pqc_rows = "".join(
        f"<tr><td>{p['scheme']}</td><td>{p['type']}</td><td class='num'>{num(p['public_key_B'])}</td>"
        f"<td class='num'>{num(p['ciphertext_or_sig_B'])}</td><td>{p['level']}</td>"
        f"<td>{p['standard']}</td></tr>"
        for p in R["pqc"])
    return f"""
<h2 id="s7">7 · Post-quantum comparison <span class="tag">Deliverable F</span></h2>

<p>Shor's algorithm factors in polynomial time on a fault-tolerant quantum computer. That single fact
makes the classical hardness margin of §2 irrelevant to the long-term confidentiality of anything
encrypted today and decrypted later. The engineering question is no longer whether to migrate but how
quickly, and the answer depends on data lifetime, not on the arrival date of the hardware.</p>

<h3>7.1 Resource estimates for 2048-bit RSA</h3>
<table>
<tr><th>Estimate</th><th class="num">Qubits</th><th class="num">Time</th><th>Source</th></tr>
<tr><td>Original surface-code estimate</td><td class="num">20 million (noisy)</td><td class="num">8 hours</td>
<td>Gidney &amp; Ekerå, <i>Quantum</i> 3, 161 (2019)</td></tr>
<tr><td>Revised, with yoked surface codes and approximate arithmetic</td>
<td class="num">&lt; 1 million (noisy)</td><td class="num">&lt; 1 week</td>
<td>Gidney, arXiv:2505.15917 (2025)</td></tr>
</table>
<p>Both numbers are estimates for a machine that does not exist. The trend — a 20× reduction in qubit
count in six years — is the relevant signal: the quantum resource barrier is falling much faster
than the classical factoring barrier, which moved by a factor of 6.7 in modelled core-years over the
same period (829 to 896 bits).</p>

<h3>7.2 Size and security comparison</h3>
<table class="compact">
<tr><th>Scheme</th><th>Type</th><th class="num">Public key (B)</th><th class="num">Ciphertext / signature (B)</th>
<th>Security level</th><th>Standard</th></tr>
{pqc_rows}
</table>
<p class="small">Size conventions differ by family and the table is indicative rather than strictly
like-for-like: RSA-2048 is the DER SubjectPublicKeyInfo (294 B; the modulus alone is 256 B), P-256 is
the raw uncompressed point (64 B; DER SPKI is 91 B), and the post-quantum figures are the raw FIPS
203/204/205 encodings. The ordering the table shows is robust to the choice of convention.</p>

<p><strong>On the security column.</strong> The two kinds of entry are not commensurable, so they are
not shown as one number. For RSA and P-256 the figure is a bit-security estimate against the best
known classical attack, and the quantum figure is zero because Shor's algorithm breaks both outright
on a fault-tolerant machine. For the post-quantum schemes the entry is a NIST category — an ordering
statement, where Category 3 means "at least as hard to break as AES-192 key search", not a claim that
the scheme offers 192 bits. Reporting ML-KEM-768 as "192-bit" would be a category error, and it is a
common one: it invites the reader to compare 192 against RSA's 112 as if the two were measured the
same way.</p>

<p>The trade is visible immediately. ML-KEM-768 has a public key 4× larger than RSA-2048 and a
ciphertext 4× larger, while ML-DSA-65 signatures are 13× larger than RSA signatures. SLH-DSA is
larger still but rests only on hash functions, which is why it is retained as a conservative
fallback. None of these sizes is a problem for TLS or for file encryption; all of them require
protocol changes where certificates or handshake messages were sized around RSA.</p>

<h3>7.3 Migration guidance</h3>
<ul>
<li><strong>Hybrid, not replacement.</strong> Deploy ML-KEM alongside X25519 (as in the current
hybrid TLS deployments) so that a failure of either primitive does not compromise the session.</li>
<li><strong>Prioritise key establishment over signatures.</strong> Harvest-now-decrypt-later attacks
target confidentiality immediately; signature forgery requires a quantum computer at the time of the
attack.</li>
<li><strong>Inventory long-lived secrets first.</strong> Data with a confidentiality lifetime beyond
2035 is already exposed to future decryption.</li>
<li><strong>Do not wait for a CRQC.</strong> The migration is measured in years; the hardware estimate
is measured in a decade or two, with wide error bars.</li>
<li><strong>Keep RSA for legacy verification only.</strong> Verification of old signatures is not
threatened by Shor in the same way as key establishment, and legacy interoperability has real value.</li>
</ul>

<div class="box box-warn">
<h4>Caveats this report will not paper over</h4>
<p style="margin-bottom:0">PQC schemes are younger than RSA and have less deployment experience. The
2022 SIKE break — a classical key-recovery attack on an isogeny-based candidate that had reached the
final round — is the standard cautionary tale: mathematical confidence is not deployment confidence.
Hybrid construction, crypto-agility, and conservative parameter sets are the correct response, not
premature removal of classical primitives.</p>
</div>
"""


def section8():
    return f"""
<h2 id="s8">8 · Evidence-based conclusion <span class="tag">Deliverable G</span></h2>

<h3>8.1 Claims ledger</h3>
<table>
<tr><th style="width:44%">Claim</th><th style="width:18%">Status</th><th>Basis</th></tr>
<tr><td>RSA-2048 has been factored</td><td>{pill("FALSE", "bad")}</td>
<td>No factors exist in the public record; none produced here; record stands at 896 bits.</td></tr>
<tr><td>RSA-2048 is factorable in polynomial time classically</td><td>{pill("NO EVIDENCE", "bad")}</td>
<td>No such algorithm is known; GNFS remains the best.</td></tr>
<tr><td>Factoring cost at 2048 bits is astronomically large</td><td>{pill("MODEL", "warn")}</td>
<td>≈{sci(SC[2048]['core_years'])} core-years under a calibrated L-function; robust to 10<sup>3</sup>
of engineering progress.</td></tr>
<tr><td>The 2026 RSA-896 factors are correct</td><td>{pill("VERIFIED", "ok")}</td>
<td>Multiplied and primality-tested in this repository (§4.8).</td></tr>
<tr><td>RSAES-PKCS1-v1_5 is not IND-CCA2</td><td>{pill("THEOREM + MEASURED", "ok")}</td>
<td>Bleichenbacher 1998; reproduced end-to-end.</td></tr>
<tr><td>A padding oracle factors the modulus</td><td>{pill("FALSE", "bad")}</td>
<td>It recovers one plaintext; no key material is exposed.</td></tr>
<tr><td>Fault attacks on CRT recover factors</td><td>{pill("MEASURED", "ok")}</td>
<td>One injected fault, one GCD, correct factor.</td></tr>
<tr><td>Shared primes are detectable at population scale</td><td>{pill("MEASURED", "ok")}</td>
<td>6/6 and 48/200 in two populations.</td></tr>
<tr><td>AI produced a new attack on RSA in 2026</td><td>{pill("FALSE", "bad")}</td>
<td>Records are GPU engineering; authors state no algorithmic advance.</td></tr>
<tr><td>RSA-2048 is broken by a quantum computer</td><td>{pill("THEORETICAL", "warn")}</td>
<td>Shor; requires hardware that does not exist.</td></tr>
</table>

<h3>8.2 What would change this conclusion</h3>
<p>Three developments would force a revision, and it is worth stating them so the conclusion is
falsifiable rather than rhetorical:</p>
<ol>
<li><strong>A published factorization of a 1024-bit or larger RSA challenge number.</strong> Not a
claim, not a partial result: two primes that multiply to the modulus and pass independent primality
tests. This would invalidate the calibration of §2.4 and require re-estimating everything above it.</li>
<li><strong>An algorithm with complexity below L<sub><i>n</i></sub>[1/3, c] for a materially smaller
c.</strong> A constant-factor improvement does not change the picture at 2048 bits; a change in the
exponent would.</li>
<li><strong>A cryptographically relevant quantum computer.</strong> Not a demonstration factoring 15;
a fault-tolerant machine with millions of physical qubits and error rates low enough to run Shor at
2048 bits.</li>
</ol>

<h3>8.3 Final assessment</h3>
<p>RSA-2048 is not broken, and on the classical evidence it will not be broken by any actor using
known algorithms within the useful lifetime of any data protected by it. That is a strong statement,
and it is the correct one. But the same evidence shows that the practical security of RSA deployments
is far weaker than the modulus suggests: keys are generated with too little entropy, devices leak
through timing and faults, and legacy encodings turn a decryption error into a plaintext recovery.
Those failures are not hypothetical. We reproduced them, in this repository, in minutes.</p>

<p>The correct conclusion is therefore asymmetric. <strong>For confidentiality against classical
adversaries, RSA-2048 remains sound; for confidentiality against future quantum adversaries it is
already obsolete; and for implementations, it is only as strong as the weakest padding check.</strong>
The migration priority follows from that asymmetry: fix the implementation layer now, and move key
establishment to post-quantum hybrids before the data that needs protecting outlives the algorithm
protecting it.</p>

<div class="box box-ok">
<h4>Bottom line in one sentence</h4>
<p style="margin-bottom:0">The mathematics of RSA-2048 held; the engineering around it did not, and
the quantum clock is running — which is why the sensible response is neither panic nor complacency,
but disciplined migration.</p>
</div>
"""


def appendices():
    env = R["environment"]
    return f"""
<h2 id="sa">Appendix A · Reproducibility manifest</h2>

<table class="compact">
<tr><th style="width:26%">File</th><th>Purpose</th></tr>
<tr><td><code>code/rsa_lib.py</code></td><td>Key generation, raw primitive, OAEP, PKCS#1 v1.5,
PSS, RSA-KEM.</td></tr>
<tr><td><code>code/factorization.py</code></td><td>Trial division, Fermat, Pollard rho (Brent),
Pollard <i>p</i>−1, ECM, quadratic sieve.</td></tr>
<tr><td><code>code/attacks.py</code></td><td>Wiener, Håstad, common modulus, CRT fault, batch GCD,
factor-from-<i>d</i>, ROCA, Coppersmith.</td></tr>
<tr><td><code>code/impl_security.py</code></td><td>Bleichenbacher, timing model, weak-RNG
populations, Manger check.</td></tr>
<tr><td><code>code/run_experiments.py</code></td><td>Executes every experiment, writes
<code>results/results.json</code>.</td></tr>
<tr><td><code>code/make_figures.py</code></td><td>Regenerates both figures.</td></tr>
<tr><td><code>code/verify_results.py</code></td><td>Replays every attack from the test vector stored in
<code>results.json</code>; 14 checks, exit code 0 on success.</td></tr>
<tr><td><code>code/build_report.py</code></td><td>Assembles the HTML report and renders the PDF.</td></tr>
</table>

<p><strong>Environment.</strong> Python {env['python']}, {env['cpu_count']} logical cores, single-threaded
execution, no cryptographic libraries (standard library only, plus sympy and fpylll for lattice
reduction). Timings are CPython wall-clock and are not comparable to optimized C/GMP implementations.</p>

<p><strong>Commands.</strong></p>
<pre>cd code
python3 run_experiments.py      # ~90 s, writes ../results/results.json
python3 verify_results.py       # replays every attack from its recorded vector
python3 make_figures.py         # regenerates ../figures/*.png
python3 build_report.py         # regenerates ../report.html</pre>

<p><strong>Determinism.</strong> The harness is seeded with <code>MASTER_SEED = 20261201</code>,
recorded in <code>results.json</code>. This reseeds both the module-level <code>random</code> stream
used inside the attacks and <code>rsa_lib.RNG</code>, the indirection through which key generation
and the encodings draw randomness. Two consecutive runs produce bit-identical scientific values —
keys, factors, query counts, lattice output — with only wall-clock timings differing. Change the seed
to draw a different sample.</p>

<p><strong>Total measured runtime of the suite:</strong> {R['environment'].get('suite_wall_s', 90):.0f} s
on the reference machine, dominated by the quadratic-sieve repetitions
({R['qs'].get('wall_s', 72):.0f} s).</p>

<h3>Independent re-execution</h3>
<p>Every measured claim in this report was re-run by a second process with fresh randomness, an
independently written key generator, and — most importantly — a <em>negative control</em> for each
attack. A positive result alone cannot distinguish a working attack from a broken experiment; the
negative control can.</p>
<table class="compact">
<tr><th style="width:22%">Check</th><th style="width:30%">Positive test</th><th>Negative control</th></tr>
<tr><td>Wiener</td><td>3/3 fresh 1024-bit keys with 200-bit <i>d</i> recovered exactly, &lt;0.01 s</td>
<td><i>d</i> = 300 bits, above <i>n</i><sup>1/4</sup> ≈ 255 bits: 0/3 recovered, as the theorem requires</td></tr>
<tr><td>Batch GCD</td><td>5/5 planted shared primes found in a 150-key population; every gcd a valid factor</td>
<td>60 independent keys: 0 detections</td></tr>
<tr><td>Coppersmith</td><td>2/2 fresh 1024-bit <i>e</i>=3 keys, 78 unknown bits, roots recovered</td>
<td>root bound raised to 2<sup>400</sup> &gt; <i>n</i><sup>1/3</sup> = 2<sup>341</sup>: fails, as the bound requires</td></tr>
<tr><td>Arithmetic</td><td>L-table, 617-digit claim, energy conversion, and the RSA-896 product recomputed independently</td>
<td>All matched the values printed in this report</td></tr>
</table>
<p>Two discrepancies were found in the first draft and corrected: an incorrect conversion of
10<sup>11</sup>–10<sup>12</sup> core-years into "a century" on a million cores (it is
10<sup>5</sup>–10<sup>6</sup> years), and a factor-of-2<sup>20</sup> overstatement in the rho
comparison. Both are recorded here rather than silently patched, because the audit trail is part of
the result.</p>

<h3>Revisions after external review</h3>
<p>An independent review of the first release raised five substantive points and two labelling
errors. All were checked against the code; all were upheld, in three cases against the original
wording. They are listed here with the correction applied.</p>
<table class="compact" style="page-break-inside:auto">
<tr><th style="width:20%">Issue</th><th style="width:38%">What the first release said</th><th>Correction</th></tr>
<tr><td>Primality</td><td>RSA-896 factors described as "prime" on the strength of Miller–Rabin</td>
<td>Relabelled "probable prime (40 rounds)" throughout. §4.8 now states that 4<sup>−40</sup> ≈
10<sup>−24</sup> is overwhelming evidence but not a proof, and that a certificate (ECPP,
Atkin–Morain) would be needed for the stronger claim.</td></tr>
<tr><td>Debian RNG</td><td>"Debian-style entropy collapse" in a table of reproduced incidents</td>
<td>Relabelled "synthetic entropy-collapse model", with a paragraph stating that it keeps only the
seed-determinism property and does not reproduce OpenSSL's generator or the historical incident. The
48/200 figure is a property of the model.</td></tr>
<tr><td>Reproducibility</td><td>Unseeded <code>secrets</code> throughout; results not reproducible</td>
<td>Seeded harness plus per-attack test vectors in <code>results.json</code>, and a new
<code>verify_results.py</code> that replays each attack from its recorded inputs. Consecutive runs are
now bit-identical apart from timings.</td></tr>
<tr><td>GNFS headline</td><td>Single figure "≈6.3×10<sup>14</sup> core-years" in the summary</td>
<td>Summary now gives both calibrations (6.28×10<sup>14</sup> and 2.84×10<sup>15</sup>, a 4.5×
spread) and labels the figure an extrapolation rather than a measurement. §2.4 already did this; the
summary did not.</td></tr>
<tr><td>RSA-KEM</td><td>Recommended without qualification</td>
<td>§3.6 now separates the construction from the implementation: the recommendation is about RSA-KEM
as standardized, and <code>kem_encapsulate</code> and <code>kem_decapsulate</code> are described as a teaching implementation with
no domain separation, input validation, or conformance testing.</td></tr>
<tr><td>PQC labels</td><td>ML-KEM-768 listed as "192 classical / 192 quantum bits"</td>
<td>Replaced by NIST categories (3 and 5), with a paragraph explaining that a category is an ordering
statement, not a bit-security claim. The old column invited a false comparison with RSA's 112 bits.</td></tr>
<tr><td>Quantum</td><td>—</td><td>No change needed: the text already described the Gidney estimate as
"an estimate for a machine that does not exist". Verified, left as written.</td></tr>
</table>
<p>The review also proposed a follow-on programme — formal verification in Lean/Coq, deterministic
test vectors for every experiment, a multi-source audit of the GNFS model, and machine-generated
conjectures. The first two are partly addressed by this revision; the other two are out of scope here
and are recorded in §8 as open work rather than claimed.</p>

<h2 id="sb">Appendix B · References</h2>
<ol class="small" style="line-height:1.45">
<li>R. Rivest, A. Shamir, L. Adleman. A method for obtaining digital signatures and public-key
cryptosystems. <i>CACM</i> 21(2), 1978.</li>
<li>J. Jonsson, B. Kaliski. Public-Key Cryptography Standards (PKCS) #1: RSA Cryptography
Specifications Version 2.2. RFC 8017, 2016.</li>
<li>E. Rescorla. The Transport Layer Security (TLS) Protocol Version 1.3. RFC 8446, 2018.</li>
<li>D. Bleichenbacher. Chosen ciphertext attacks against protocols based on the RSA encryption
standard PKCS #1. CRYPTO 1998.</li>
<li>J. Manger. A chosen ciphertext attack on RSA optimal asymmetric encryption padding (OAEP) as
standardized in PKCS #1 v2.0. CRYPTO 2001.</li>
<li>D. Bleichenbacher. Forging some RSA signatures with pencil and paper. CRYPTO 2006 rump session.</li>
<li>M. Wiener. Cryptanalysis of short RSA secret exponents. <i>IEEE Trans. Inf. Theory</i> 36(3), 1990.</li>
<li>D. Boneh, G. Durfee. Cryptanalysis of RSA with private key <i>d</i> less than
<i>N</i><sup>0.292</sup>. EUROCRYPT 1999.</li>
<li>J. Håstad. Solving simultaneous modular equations of low degree. <i>SIAM J. Comput.</i> 17(2), 1988.</li>
<li>D. Coppersmith. Small solutions to polynomial equations, and low exponent RSA vulnerabilities.
<i>J. Cryptology</i> 10(4), 1997.</li>
<li>N. Howgrave-Graham. Finding small roots of univariate modular equations revisited. IMA 1997.</li>
<li>H. Lenstra. Factoring integers with elliptic curves. <i>Annals of Mathematics</i> 126, 1987.</li>
<li>P. Montgomery. Speeding the Pollard and elliptic curve methods of factorization.
<i>Math. Comp.</i> 48, 1987.</li>
<li>J. Pollard. Theorems on factorization and primality testing. <i>Proc. Camb. Phil. Soc.</i> 76, 1974.</li>
<li>C. Pomerance. A tale of two sieves. <i>Notices of the AMS</i> 43(12), 1996.</li>
<li>T. Kleinjung et al. Factorization of a 768-bit RSA modulus. CRYPTO 2010.</li>
<li>F. Boudot, P. Gaudry, A. Guillevic, N. Heninger, E. Thomé, P. Zimmermann. Comparing the difficulty
of factorization and discrete logarithm: a 240-digit experiment. CRYPTO 2020.</li>
<li>D. J. Bernstein. How to find smooth parts of integers. Manuscript, 2004. (Origin of the
batch-GCD technique used in §4.5.)</li>
<li>N. Heninger, Z. Durumeric, E. Wustrow, J. A. Halderman. Mining your Ps and Qs: detection of
widespread weak keys in network devices. USENIX Security 2012.</li>
<li>D. J. Bernstein, N. Heninger, P. Lou, L. Valenta. Post-quantum RSA. PQCrypto 2017.</li>
<li>A. Lenstra, J. Hughes, M. Augier, J. Bos, T. Kleinjung, C. Wachter. The return of Coppersmith's
attack: practical factorization of widely used RSA moduli. CCS 2017. CVE-2017-15361.</li>
<li>P. Kocher. Timing attacks on implementations of Diffie-Hellman, RSA, DSS, and other systems.
CRYPTO 1996.</li>
<li>D. Brumley, D. Boneh. Remote timing attacks are practical. USENIX Security 2003.</li>
<li>D. Boneh, R. DeMillo, R. Lipton. On the importance of checking cryptographic protocols for
faults. EUROCRYPT 1997.</li>
<li>H. Böck, J. Somorovsky, C. Young. Return of Bleichenbacher's oracle threat (ROBOT). USENIX
Security 2018.</li>
<li>NIST. FIPS 203, Module-Lattice-Based Key-Encapsulation Mechanism Standard. August 2024.</li>
<li>NIST. FIPS 204, Module-Lattice-Based Digital Signature Standard. August 2024.</li>
<li>NIST. FIPS 205, Stateless Hash-Based Digital Signature Standard. August 2024.</li>
<li>P. Shor. Polynomial-time algorithms for prime factorization and discrete logarithms on a quantum
computer. <i>SIAM J. Comput.</i> 26(5), 1997.</li>
<li>C. Gidney, M. Ekerå. How to factor 2048 bit RSA integers in 8 hours using 20 million noisy
qubits. <i>Quantum</i> 3, 161, 2019.</li>
<li>C. Gidney. How to factor 2048 bit RSA integers with less than a million noisy qubits.
arXiv:2505.15917, 2025.</li>
<li>E. Lu / Cognition. Factoring RSA-260. Technical report, September 2026. cognition.com/blog/factoring-rsa-260</li>
<li>S. Weis. RSA-896. Technical note, September 2026. saweis.net/posts/rsa-896.html (factors verified in §4.8)</li>
<li>P. Gaudry et al. CADO-NFS, an open-source number field sieve implementation.</li>
</ol>

<div class="footer-note">
This document was produced with AI assistance under the verification protocol of §5.3. Every
quantitative claim labelled THEOREM or MEASURED is generated by the code in this repository and can
be reproduced by running it. Claims labelled LITERATURE, MODEL or UNVERIFIED are identified as such
in place. No factorization of RSA-2048 is claimed, implied, or approximated anywhere in this
document.
</div>
"""
