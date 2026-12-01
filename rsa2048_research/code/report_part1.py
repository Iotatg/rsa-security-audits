"""report_part1.py -- cover, contents, executive summary, sections 1-3."""

from report_common import R, fig_b64, sci, num, pill

K = R["rsa_correctness"]["keygen"]
SC = {row["bits"]: row for row in R["scaling"]["rows"]}
S2048 = SC[2048]


def cover():
    return f"""
<div class="cover">
  <div class="cover-top">
    <div class="eyebrow">Independent Cryptographic Research · Project RSA-2048</div>
    <h1 style="margin-top:14pt">RSA-2048:<br/>A Mathematical and<br/>Implementation Security Assessment</h1>
    <div class="subtitle">Classical cryptanalysis, implementation failure modes, and post-quantum
    posture — established through reproducible experiment rather than assertion.</div>
  </div>

  <div class="box" style="margin-top:0">
    <h4>Epistemic policy of this report</h4>
    <p style="margin-bottom:4pt">We did not assume that RSA-2048 is breakable, and we did not assume
    that it is secure. Every statement below carries one of five labels:</p>
    <p class="kv" style="margin-bottom:4pt">
      {pill("THEOREM", "ok")} proved, with the derivation given &nbsp;
      {pill("MEASURED", "ok")} produced by code in this repository &nbsp;
      {pill("LITERATURE", "neutral")} published and independently reviewed &nbsp;
      {pill("MODEL", "warn")} an estimate from a stated model &nbsp;
      {pill("UNVERIFIED", "bad")} asserted by a third party, not confirmed here
    </p>
    <p style="margin-bottom:0">No factorization is reported unless the factors multiply to the modulus
    and pass primality testing inside this repository. No padding-oracle result is described as a
    factoring result. No attack on one implementation is generalised to all implementations.</p>
  </div>

  <p style="margin-top:14pt; font-size:10.4pt; color:#333"><strong>Abstract.</strong> We rebuilt RSA
  from the group axioms upward, implemented seven factoring algorithms and six attack classes, and
  measured what each one actually achieves. RSA-2048 survives every classical method we could bring to
  bear, by a margin of about ten orders of magnitude over the current record. What does not survive
  is the implementation layer: weak randomness, shared primes, faulty CRT, small private exponents and
  padding oracles each yield keys or plaintexts without touching a 2048-bit modulus. The 2026
  factorization records are verified here at 896 bits, and are engineering results rather than
  mathematical ones.</p>

  <div class="meta">
    <strong>Version</strong> 1.1 &nbsp;·&nbsp; <strong>Date</strong> 1 December 2026 &nbsp;·&nbsp;
    <strong>Classification</strong> public research &nbsp;·&nbsp;
    <strong>Artifacts</strong> 6 core modules, ≈2,200 lines, 1 results file, 2 figures<br/>
    <strong>Reproduction</strong> <code>python3 code/run_experiments.py</code> regenerates every
    number in this document on a single machine in about 90 seconds, and
    <code>python3 code/verify_results.py</code> replays each attack from its recorded inputs.<br/>
    <strong>Revision</strong> 1.1 applies the corrections listed in Appendix A after external review.
  </div>
</div>
"""


def toc(pages=None):
    items = [
        ("0", "Executive summary and assessment", "A"),
        ("1", "Mathematical foundations", "B"),
        ("2", "The factorization laboratory", "B"),
        ("3", "Encryption, signature, KEM and key-transport schemes", "C"),
        ("4", "Implementation security: six reproducible failure classes", "D"),
        ("5", "AI-assisted cryptographic research", "E"),
        ("6", "Proof annex: statements, assumptions, derivations", "Area 6"),
        ("7", "Post-quantum comparison", "F"),
        ("8", "Evidence-based conclusion", "G"),
    ]
    pages = pages or {}

    def right(label, key):
        p = pages.get(key)
        tail = f" · p.&nbsp;{p}" if p else ""
        return f'<span class="toc-right">{label}{tail}</span>'

    rows = "".join(
        f'<li>{n}. {t} {right("Deliverable " + d, n)}</li>' for n, t, d in items)
    app = "".join(
        f'<li>{lab}. {t} {right("", lab)}</li>'
        for lab, t in (("A", "Reproducibility manifest and execution log"),
                       ("B", "References")))
    return f"""
<div class="toc">
  <h2 style="margin-top:0">Contents</h2>
  <ol>{rows}</ol>
  <h3>Appendices</h3>
  <ol style="counter-reset:none">{app}</ol>
  <div class="box box-warn" style="margin-top:16pt">
    <h4>How to read the central negative result</h4>
    <p style="margin-bottom:0">This report contains no factorization of RSA-2048, and none is
    possible with the methods and resources described here. That is not a failure of the
    investigation; it is its principal finding. What the investigation <em>does</em> establish is
    that the practical security of deployed RSA systems is routinely lost at layers that have
    nothing to do with the hardness of factoring — and those losses are reproducible in minutes.</p>
  </div>
</div>
"""


def executive():
    rho80 = [r for r in R["rho"]["rows"] if r["bits"] == 80][0]
    qs80 = [r for r in R["qs"]["rows"] if r["bits"] == 80][0]
    bl = R["impl_attacks"]["bleichenbacher"]
    return f"""
<h2 id="s0">0 · Executive summary and assessment <span class="tag">Deliverable A</span></h2>

<p><strong>Verdict.</strong> RSA-2048 has not been factored. No public result, and nothing produced
in this investigation, provides a feasible classical path to factoring a 2048-bit semiprime. The
strongest public factorization remains in the 896-bit range, verified independently in §4.8 of this
report. At the same time, the statement "RSA-2048 is secure" is false as stated, because it conflates
three different claims: that the <em>modulus</em> cannot be factored, that the <em>scheme</em> is
secure under its stated notion, and that the <em>implementation</em> does not leak. Only the first is
supported by the evidence at 2048 bits; the second and third fail routinely, and we reproduce those
failures here.</p>

<table>
<tr><th style="width:38%">Question</th><th style="width:14%">Status</th><th>Basis</th></tr>
<tr><td>Can RSA-2048 be factored with known classical algorithms and plausible resources?</td>
    <td>{pill("NO", "ok")}</td>
    <td>Extrapolated model, not a measurement: {sci(S2048['core_years'])} core-years under the 829-bit
    calibration, {sci(S2048['core_years_cal768'])} under the 768-bit one — a spread of 4.5×. Even the
    lower bound is {sci(S2048['years_on_1e6_cores'])} years on a million cores, more than ten orders
    of magnitude beyond the 896-bit record (§2.4).</td></tr>
<tr><td>Is the RSA primitive (raw modular exponentiation) semantically secure?</td>
    <td>{pill("NO", "bad")}</td>
    <td>Deterministic: an attacker distinguishes two chosen plaintexts with one encryption. This is
    why encodings exist (§3.1).</td></tr>
<tr><td>Is RSAES-PKCS1-v1_5 encryption secure against chosen ciphertext attack?</td>
    <td>{pill("NO", "bad")}</td>
    <td>Bleichenbacher 1998; reproduced here: plaintext recovered in
    {num(bl['queries'])} oracle queries, {bl['wall_s']} s, without factoring anything (§4.6).</td></tr>
<tr><td>Are RSAES-OAEP, RSASSA-PSS and RSA-KEM sound constructions?</td>
    <td>{pill("YES", "ok")}</td>
    <td>IND-CCA2 / EUF-CMA in the random oracle model, subject to correct implementation (§3.3–3.7).</td></tr>
<tr><td>Do implementation defects break real keys?</td>
    <td>{pill("YES", "bad")}</td>
    <td>Six classes reproduced: weak RNG, shared primes, small <i>d</i>, faulty CRT, timing leakage,
    padding oracles (§4).</td></tr>
<tr><td>Is RSA-2048 secure against a cryptographically relevant quantum computer?</td>
    <td>{pill("NO", "bad")}</td>
    <td>Shor's algorithm; resource estimate below one million noisy qubits and under a week
    (Gidney 2025). Not a classical statement (§7).</td></tr>
<tr><td>Did AI discover new factoring mathematics in 2026?</td>
    <td>{pill("NO EVIDENCE", "warn")}</td>
    <td>The 2026 records came from GPU ports of GNFS; the authors state there was no algorithmic
    advance (§5).</td></tr>
</table>

<h3>Five findings that carry the argument</h3>

<p><strong>1. The hardness margin is enormous, and it is a margin in engineering, not in kind.</strong>
The general number field sieve is sub-exponential: cost grows like
exp(1.923·(ln n)<sup>1/3</sup>·(ln ln n)<sup>2/3</sup>). Calibrated on RSA-250 (829 bits,
2,700 core-years in 2020), the model puts 2048 bits at {sci(S2048['core_years'])} core-years. Even
granting three orders of magnitude of algorithmic and hardware progress, the figure remains out of
reach for any actor for decades. This is a quantitative statement with stated assumptions, not a
claim of impossibility.</p>

<p><strong>2. The public record moved in 2026, but not in the direction that matters for 2048 bits.</strong>
Two records fell: RSA-260 (862 bits) in September and RSA-896 (896 bits) sixteen days later. Both
were produced by porting CADO-NFS's lattice siever to GPUs and running it on idle capacity. We
verified the published RSA-896 factors arithmetically: they multiply to the 270-digit challenge
modulus, and each passes 40 rounds of Miller–Rabin. That is overwhelming evidence of primality, not
a primality <em>proof</em> — a formal claim would need a certificate (ECPP or Atkin–Morain), which we
did not produce. Neither result changes the asymptotic cost of GNFS, and both authors say
so explicitly. The security boundary that moved is 1024 bits, not 2048.</p>

<p><strong>3. The scheme layer is where deployed RSA actually fails.</strong> RSAES-PKCS1-v1_5
encryption is not IND-CCA2 secure; a decryption oracle that distinguishes padding failures recovers
the plaintext. We implemented the full Bleichenbacher attack against a 512-bit toy key and recovered
the message in {num(bl['queries'])} queries. The attack yields a plaintext — one message — and
nothing else. It does not yield the private key and it does not factor the modulus. Confusing the two
is the most common error in public discussion of RSA breaks.</p>

<p><strong>4. Key generation, not mathematics, is the weakest link in practice.</strong> A population
of 200 keys in which six share a prime is fully broken by a batch GCD in milliseconds (6/6 detected).
A simulation of the Debian OpenSSL entropy collapse (2<sup>10</sup> PRNG states) leaks 48 shared
primes across 200 keys. A single faulty CRT signature yields a factor through one GCD. A 1024-bit key
with a 200-bit private exponent is broken by continued fractions in {R['math_attacks']['wiener']['seconds']} s.
None of these attacks touch a 2048-bit modulus.</p>

<p><strong>5. The quantum timeline, not the classical one, should drive migration.</strong> Shor's
algorithm makes the factoring problem polynomial-time on a quantum computer. The 2025 resource
estimate is under one million noisy qubits and under a week for 2048-bit RSA. The correct reading is
not "RSA is broken today" but "harvest-now-decrypt-later makes confidentiality of long-lived data
already conditional".</p>

<h3>Where each deliverable is answered</h3>
<table class="compact">
<tr><th style="width:8%">Ref</th><th style="width:42%">Deliverable</th><th>Location and form</th></tr>
<tr><td><strong>A</strong></td><td>RSA-2048 security assessment</td><td>§0 verdict table; §2.4 quantitative model; §8 claims ledger</td></tr>
<tr><td><strong>B</strong></td><td>Mathematical research report</td><td>§1 foundations; §2 factorization laboratory; §6 proofs</td></tr>
<tr><td><strong>C</strong></td><td>Encryption and signature scheme comparison</td><td>§3, seven schemes across four object types</td></tr>
<tr><td><strong>D</strong></td><td>Reproducible toy-number experiments</td><td>§4, a dozen experiments; code in <code>code/</code>; raw data in <code>results/results.json</code></td></tr>
<tr><td><strong>E</strong></td><td>AI-assisted cryptographic research findings</td><td>§5, capability matrix and verification protocol</td></tr>
<tr><td><strong>F</strong></td><td>Post-quantum cryptography comparison</td><td>§7, nine schemes with sizes, security levels and standards</td></tr>
<tr><td><strong>G</strong></td><td>Evidence-based conclusion</td><td>§8, falsifiable claims ledger and revision conditions</td></tr>
</table>

<div class="box box-warn">
<h4>What this report does not claim</h4>
<p style="margin-bottom:0">It does not claim that RSA-2048 is broken, that a factorization was found,
that a padding oracle factors a modulus, that a break of one library breaks all libraries, or that
AI has produced a new attack on RSA. Any reading of this document that concludes otherwise is a
misreading of it.</p>
</div>
"""


def section1():
    return f"""
<h2 id="s1">1 · Mathematical foundations <span class="tag">Area 1 · Deliverable B</span></h2>

<h3>1.1 The primitive</h3>
<p>RSA is a trapdoor permutation on the multiplicative monoid of integers modulo <i>n</i>. Key
generation chooses two distinct primes <i>p</i>, <i>q</i>, sets <i>n</i> = <i>pq</i>, selects a public
exponent <i>e</i> coprime to λ(<i>n</i>), and computes <i>d</i> ≡ <i>e</i><sup>−1</sup> mod λ(<i>n</i>).
Encryption is <i>c</i> = <i>m</i><sup><i>e</i></sup> mod <i>n</i>; decryption is <i>m</i> =
<i>c</i><sup><i>d</i></sup> mod <i>n</i>. The public key is (<i>n</i>, <i>e</i>); the private key is
(<i>n</i>, <i>d</i>), usually stored with (<i>p</i>, <i>q</i>, <i>d</i><sub>p</sub>,
<i>d</i><sub>q</sub>, <i>q</i><sup>−1</sup> mod <i>p</i>) for CRT acceleration.</p>

<p>Everything else in this report is either a statement about the group (ℤ/<i>n</i>ℤ)<sup>×</sup>, a
statement about the encoding layer that wraps this permutation, or a statement about the code that
implements it. Keeping those three layers separate is the single most useful discipline in RSA
security analysis.</p>

<h3>1.2 Correctness</h3>
<p><strong>Theorem 1.</strong> Let <i>n</i> = <i>pq</i> with <i>p</i> ≠ <i>q</i> prime, and let
<i>e</i>, <i>d</i> satisfy <i>ed</i> ≡ 1 (mod λ(<i>n</i>)), where λ(<i>n</i>) = lcm(<i>p</i>−1,
<i>q</i>−1). Then for every integer <i>m</i>, (<i>m</i><sup><i>e</i></sup>)<sup><i>d</i></sup> ≡
<i>m</i> (mod <i>n</i>).</p>

<p><strong>Proof.</strong> Write <i>ed</i> = 1 + <i>t</i>λ(<i>n</i>) for some integer <i>t</i> ≥ 0.
Fix <i>m</i>. If <i>p</i> divides <i>m</i> then both sides are 0 modulo <i>p</i>. Otherwise Fermat's
little theorem gives <i>m</i><sup><i>p</i>−1</sup> ≡ 1 (mod <i>p</i>); since λ(<i>n</i>) is a multiple
of <i>p</i>−1, <i>m</i><sup>λ(<i>n</i>)</sup> ≡ 1 (mod <i>p</i>), hence
<i>m</i><sup><i>ed</i></sup> = <i>m</i>·(<i>m</i><sup>λ(<i>n</i>)</sup>)<sup><i>t</i></sup> ≡
<i>m</i> (mod <i>p</i>). The same argument modulo <i>q</i> gives congruence modulo <i>q</i>. Since
<i>p</i> and <i>q</i> are coprime, the Chinese remainder theorem gives congruence modulo <i>n</i>. ∎</p>

<p>The proof is verified computationally in <code>rsa_lib.py</code> (round-trip tests for all
encodings) and structurally in <code>tests</code>: the CRT path is checked against the non-CRT path
for edge cases <i>m</i> ∈ {{0, 1, 2, 12345, <i>n</i>−1}}, including messages that share a factor with
<i>n</i> — the case where the naive "gcd(<i>m</i>,<i>n</i>)=1" argument silently fails.</p>

<h3>1.3 Euler versus Carmichael</h3>
<p>Euler's totient φ(<i>n</i>) = (<i>p</i>−1)(<i>q</i>−1) is the order of the unit group only when
<i>n</i> is prime. For <i>n</i> = <i>pq</i> the group (ℤ/<i>n</i>ℤ)<sup>×</sup> is isomorphic to
(ℤ/<i>p</i>ℤ)<sup>×</sup> × (ℤ/<i>q</i>ℤ)<sup>×</sup>, so its exponent is
λ(<i>n</i>) = lcm(<i>p</i>−1, <i>q</i>−1) = φ(<i>n</i>)/gcd(<i>p</i>−1, <i>q</i>−1). Using λ produces
a private exponent up to a factor gcd(<i>p</i>−1, <i>q</i>−1) smaller, hence faster decryption, and
is what FIPS 186-5 requires. In our generated 1024-bit key the ratio φ/λ was
{R['rsa_correctness']['totients']['phi_over_lambda']} — for random primes this ratio is small with
high probability, but it is not bounded by a constant.</p>

<p>The distinction matters for attack analysis: results stated as "<i>d</i> &lt; <i>N</i><sup>1/4</sup>"
(Wiener) assume <i>ed</i> ≡ 1 mod φ. If a library uses λ, the theorem's hypothesis is not literally
satisfied, and an experiment that generates keys with λ and then applies Wiener's test can fail for
reasons that have nothing to do with the attack. We hit exactly this in development; §4.4 documents
the correction.</p>

<h3>1.4 What is actually assumed</h3>
<table>
<tr><th style="width:26%">Assumption</th><th>Statement</th><th style="width:22%">Relation to the others</th></tr>
<tr><td><strong>Factoring</strong></td><td>Given <i>n</i> = <i>pq</i>, no efficient algorithm outputs
<i>p</i> or <i>q</i>.</td><td>The strongest, most studied assumption.</td></tr>
<tr><td><strong>RSA problem</strong></td><td>Given (<i>n</i>, <i>e</i>, <i>c</i>), no efficient
algorithm outputs <i>m</i> = <i>c</i><sup><i>d</i></sup>.</td><td>Factoring ⇒ RSA inversion. The
converse is <em>not</em> known for general <i>e</i>.</td></tr>
<tr><td><strong>Strong RSA</strong></td><td>Given <i>n</i> and <i>x</i>, hard to find <i>y</i>, <i>r</i> &gt; 1
with <i>y</i><sup><i>r</i></sup> ≡ <i>x</i>.</td><td>Implied by neither; used by some signature schemes.</td></tr>
<tr><td><strong>Semantic security</strong></td><td>No efficient adversary distinguishes encryptions of
two chosen messages.</td><td>Requires randomised encoding. Raw RSA fails immediately.</td></tr>
</table>

<p>The direction of the reduction is worth stating precisely, because it is frequently reversed in
informal writing. If factoring is easy, RSA is broken. If RSA inversion is easy, factoring is not
known to be easy. The security of RSA therefore rests on an assumption that is <em>stronger</em> than
"factoring is hard", and a proof that factoring is hard would not by itself prove RSA secure.</p>

<p>There is one important special case: for <i>e</i> = 2 (Rabin encryption), inversion is provably
equivalent to factoring. This is why Rabin is "provably as hard as factoring" and RSA is not. The
equivalence does not carry over to <i>e</i> = 3 or <i>e</i> = 65537.</p>

<h3>1.5 Complexity landscape</h3>
<p>FACTORING is in NP (the factors are a short certificate), is not known to be NP-complete, and is
not known to be in P. The best classical algorithms are sub-exponential but super-polynomial, which
is the entire basis of deployed RSA. The standard yardstick is the L-notation</p>
<pre>L_n[α, c] = exp( c · (ln n)^α · (ln ln n)^(1−α) )</pre>
<p>with α = 1 giving polynomial time and α = 0 exponential time. The general number field sieve
achieves α = 1/3, c = (64/9)<sup>1/3</sup> ≈ 1.923; the quadratic sieve achieves α = 1/2, c = 1;
ECM achieves L<sub><i>p</i></sub>[1/2, √2] in the size of the smallest factor <i>p</i>. Shor's
algorithm achieves α = 0 — polynomial time — on a quantum computer, which is a change of regime, not
an improvement of constant.</p>

<div class="box">
<h4>Why "2048 bits" is not twice "1024 bits"</h4>
<p style="margin-bottom:0">Because the cost is L<sub><i>n</i></sub>[1/3, 1.923], doubling the modulus
does not double the work. In the calibrated model of §2.4, moving from 1024 to 2048 bits multiplies
the cost by roughly {sci(S2048['core_years'] / SC[1024]['core_years'], 1)}. This is why key-size
recommendations are not linear, and why the 2026 records at 862 and 896 bits say almost nothing about
2048 bits.</p>
</div>
"""


def section2():
    rho80 = [r for r in R["rho"]["rows"] if r["bits"] == 80][0]
    rows_rho = "".join(
        f"<tr><td class='num'>{r['bits']}</td><td class='num'>{r['small_factor_bits']}</td>"
        f"<td class='num'>{r['seconds']:.4f}</td><td class='num'>{num(r['iterations'][1])}</td>"
        f"<td>{pill('ok' if r['success'] else 'fail', 'ok' if r['success'] else 'bad')}</td></tr>"
        for r in R["rho"]["rows"])
    rows_qs = "".join(
        f"<tr><td class='num'>{r['bits']}</td><td class='num'>{r['seconds']:.3f}</td>"
        f"<td class='num'>{r['B']}</td><td class='num'>{r['relations']}</td>"
        f"<td>{pill('ok' if r['success'] else 'fail', 'ok' if r['success'] else 'bad')}</td></tr>"
        for r in R["qs"]["rows"])
    rows_ecm = "".join(
        f"<tr><td class='num'>{r['factor_bits']}</td><td class='num'>{num(r['B1'])}</td>"
        f"<td class='num'>{r['curves']}</td><td class='num'>{r['seconds']:.3f}</td>"
        f"<td class='num'>{r['curve_used'] if r['curve_used'] is not None else '—'}</td>"
        f"<td>{pill('ok' if r['success'] else 'fail', 'ok' if r['success'] else 'bad')}</td></tr>"
        for r in R["ecm"]["rows"])

    return f"""
<h2 id="s2">2 · The factorization laboratory <span class="tag">Area 2 · Deliverable B</span></h2>

<p>Six algorithms were implemented from scratch and benchmarked on this machine. The purpose is not to
compete with optimized implementations — ours is pure Python and 10<sup>2</sup>–10<sup>3</sup>× slower
than GMP-based code — but to make the <em>scaling behaviour</em> visible and to establish that each
claimed success is a genuine factorization, checked by exact division.</p>

<h3>2.1 What each algorithm assumes, and where it stops</h3>
<table>
<tr><th style="width:16%">Algorithm</th><th style="width:26%">Mathematical idea</th>
<th style="width:18%">Complexity</th><th>Failure mode</th></tr>
<tr><td>Trial division</td><td>Enumerate primes up to √<i>n</i>.</td><td>O(π(√<i>n</i>))</td>
<td>Exponential in log <i>n</i>; useless beyond ~10<sup>12</sup>.</td></tr>
<tr><td>Fermat</td><td>Write <i>n</i> = <i>a</i><sup>2</sup> − <i>b</i><sup>2</sup> = (<i>a</i>−<i>b</i>)(<i>a</i>+<i>b</i>).</td>
<td>O((<i>p</i>−<i>q</i>)<sup>2</sup>/√<i>n</i>)</td>
<td>Requires <i>p</i> ≈ <i>q</i> to within <i>n</i><sup>1/4</sup>; random RSA primes are not close.</td></tr>
<tr><td>Pollard rho</td><td>Birthday collision in the orbit of <i>x</i> ↦ <i>x</i><sup>2</sup>+<i>c</i>.</td>
<td>O(<i>n</i><sup>1/4</sup>)</td><td>Depends on smallest factor; hopeless at 1024-bit factors.</td></tr>
<tr><td>Pollard <i>p</i>−1</td><td>If <i>p</i>−1 is <i>B</i>-smooth, exponentiate to kill the group.</td>
<td>O(<i>B</i> log <i>B</i>)</td><td>Fails whenever <i>p</i>−1 has a large prime factor (almost always).</td></tr>
<tr><td>ECM</td><td>Pollard <i>p</i>−1 on a random elliptic curve; group order varies.</td>
<td>L<sub><i>p</i></sub>[1/2, √2]</td><td>Cost depends on factor size, not <i>n</i>; ~10<sup>42</sup>
operations for a 1024-bit factor.</td></tr>
<tr><td>Quadratic sieve</td><td>Collect <i>x</i><sup>2</sup> ≡ <i>y</i> (mod <i>n</i>) with smooth
<i>y</i>; linear algebra over GF(2).</td><td>L<sub><i>n</i></sub>[1/2, 1]</td>
<td>Sub-exponential but far slower than GNFS above ~120 digits.</td></tr>
<tr><td>GNFS</td><td>Same, over a number field with a degree-<i>d</i> polynomial.</td>
<td>L<sub><i>n</i></sub>[1/3, 1.923]</td><td>Only known sub-exponential algorithm of practical
scale; enormous engineering complexity.</td></tr>
<tr><td>Coppersmith</td><td>LLL on a lattice of polynomials vanishing at a small root.</td>
<td>Polynomial in log <i>n</i></td><td>Finds <em>small</em> roots only; not a general factoring
algorithm.</td></tr>
</table>

<h3>2.2 Measured behaviour</h3>
<div class="figure">
  <img src="{fig_b64('fig2_benchmarks.png')}" alt="benchmarks"/>
  <div class="caption"><strong>Figure 1.</strong> Left: median wall-clock time of three runs for
  Pollard rho and the quadratic sieve on random semiprimes of the stated size. Right: ECM stage-1
  time as a function of the smallest factor. The vertical axis is logarithmic; the slopes are the
  empirical complexity. Absolute times reflect a pure-Python implementation and should be read only
  as shape, not as a performance claim.</div>
</div>

<table class="compact">
<tr><th>rho: modulus bits</th><th>small factor bits</th><th>seconds (median)</th><th>iterations</th><th>result</th></tr>
{rows_rho}
</table>

<table class="compact">
<tr><th>QS: modulus bits</th><th>seconds (median)</th><th>factor-base bound B</th><th>relations</th><th>result</th></tr>
{rows_qs}
</table>

<table class="compact">
<tr><th>ECM: factor bits</th><th>B1</th><th>curve budget</th><th>seconds</th><th>curve that succeeded</th><th>result</th></tr>
{rows_ecm}
</table>

<p>Two observations matter. First, rho's cost tracks the size of the <em>smallest factor</em>, not of
<i>n</i>: an 80-bit semiprime with two 40-bit factors falls in {rho80['seconds']:.2f} s, while a
2048-bit semiprime with two 1024-bit factors is beyond reach by a factor of roughly
2<sup>492</sup> ≈ 10<sup>148</sup> relative to that benchmark, because rho's cost scales as the
square root of the smallest factor. Second, ECM behaves the same way: it is the tool of choice
for finding a 60-digit factor inside a much larger number, and it is irrelevant against balanced
1024-bit factors, where its cost is ≈exp(√(2·ln <i>p</i>·ln ln <i>p</i>)) ≈
10<sup>42</sup> curve operations.</p>

<h3>2.3 GNFS and the record curve</h3>
<p>The general number field sieve is the only algorithm that has ever factored a number above 130
digits. Its five stages — polynomial selection, sieving, filtering, linear algebra, and square root —
are each substantial engineering artifacts. The sieving stage dominates and is embarrassingly
parallel, which is exactly why the 2026 records were achieved by rewriting it for GPUs rather than by
improving the mathematics.</p>

<table>
<tr><th>Record</th><th class="num">bits</th><th class="num">digits</th><th>Year</th>
<th>Resources</th><th>Status</th></tr>
<tr><td>RSA-768</td><td class="num">768</td><td class="num">232</td><td>2009</td>
<td>≈2,000 core-years</td><td>{pill("LITERATURE", "neutral")}</td></tr>
<tr><td>RSA-250</td><td class="num">829</td><td class="num">250</td><td>2020</td>
<td>≈2,700 core-years, CADO-NFS</td><td>{pill("LITERATURE", "neutral")}</td></tr>
<tr><td>RSA-260</td><td class="num">862</td><td class="num">260</td><td>2026</td>
<td>≈13.5 GPU-years, Devin-assisted GPU siever</td><td>{pill("REPORTED", "warn")}</td></tr>
<tr><td>RSA-896</td><td class="num">896</td><td class="num">270</td><td>2026</td>
<td>≈30 GPU-years on ≤2,048 H100, Claude-assisted CADO-NFS port</td><td>{pill("VERIFIED HERE", "ok")}</td></tr>
<tr><td>RSA-2048</td><td class="num">2048</td><td class="num">617</td><td>—</td>
<td>≈{sci(S2048['core_years'])} core-years (model)</td><td>{pill("NOT FACTORED", "ok")}</td></tr>
</table>
<p class="small">The 2026 figures are as reported by their authors (Cognition; S. Weis). Only the
RSA-896 arithmetic is independently verified in this report (§4.8); the GPU-year figures are not
reproducible on a single machine and are cited, not measured.</p>

<h3>2.4 Extrapolation, with its assumptions exposed</h3>
<p>The model is the standard GNFS heuristic cost, calibrated so that 829 bits equals the 2,700
core-years actually spent on RSA-250. Two calibrations are shown because the choice matters: the
2009 RSA-768 result cost about 2,000 core-years, and the ratio between the two calibrations measures
how much of the historical progress came from engineering rather than from the asymptotic law.</p>

<table class="compact">
<tr><th>Modulus bits</th><th>L<sub>n</sub> relative to 829</th><th>core-years (cal. 829)</th>
<th>core-years (cal. 768)</th><th>years on 10<sup>6</sup> cores</th></tr>
{"".join(f"<tr><td class='num'>{r['bits']}</td><td class='num'>{sci(r['L_relative_to_829'], 2)}</td>"
         f"<td class='num'>{sci(r['core_years'], 2)}</td><td class='num'>{sci(r['core_years_cal768'], 2)}</td>"
         f"<td class='num'>{sci(r['years_on_1e6_cores'], 2)}</td></tr>"
         for r in R['scaling']['rows'])}
</table>

<p>The two calibrations differ by a factor of 4.5, which is the measure of how much the 2009→2020
period beat the asymptotic law through better polynomials, better sieving, and faster hardware. The
truth for a future 2048-bit computation lies somewhere between the two rows and is much more likely
to be nearer the lower one, because the same engineering pressure that produced that factor of 4.5
will continue to apply.</p>

<div class="figure">
  <img src="{fig_b64('fig1_scaling.png')}" alt="scaling"/>
  <div class="caption"><strong>Figure 2.</strong> GNFS cost model on a logarithmic vertical axis,
  calibrated at RSA-250. Markers: RSA-768 (2009), RSA-250 (2020), RSA-896 (2026), RSA-2048. The gap
  between the 896-bit record and 2048 bits is about ten orders of magnitude. Reference lines mark one
  million core-years and the age of the universe.</div>
</div>

<p><strong>Result.</strong> At 2048 bits the model gives {sci(S2048['core_years'])} core-years under
the 829-bit calibration and {sci(S2048['core_years_cal768'])} under the 768-bit calibration. On a
dedicated cluster of one million cores that is {sci(S2048['years_on_1e6_cores'])} years. At 10 W per
core the energy comes to {sci(S2048['energy_J_at_10W'])} J, or about
{num(S2048['energy_J_at_10W'] / 6.3e20)} times the world's annual primary energy consumption.</p>

<h4>Why the conclusion survives the model's weaknesses</h4>
<p>The L-function is asymptotic: it ignores constants, polynomial-selection quality, memory
hierarchy, and the large-prime variation. Historically, engineering progress has beaten the
asymptotic growth — between 2009 and 2020 the modulus grew by 61 bits while the core-year count grew
by only a factor of 1.35, whereas the model predicts a factor of 6.1. Suppose that same rate of
engineering progress continued for another three decades: a factor of 10<sup>3</sup> improvement
would still leave 2048 bits at ≈10<sup>11</sup>–10<sup>12</sup> core-years, i.e. 10<sup>5</sup>–10<sup>6</sup>
years on a million cores. The conclusion is robust to any plausible correction because the gap is ten orders
of magnitude, not a factor of two.</p>

<h3>2.5 Coppersmith is not a factoring algorithm</h3>
<p>Coppersmith's method finds a small root <i>x</i><sub>0</sub> of a monic polynomial <i>f</i> modulo
<i>N</i> when |<i>x</i><sub>0</sub>| &lt; <i>N</i><sup>1/deg <i>f</i></sup>, using LLL on a lattice
of shifts of <i>f</i>. It factors <i>N</i> only when the attacker already possesses partial
information — high bits of a factor, a stereotyped message with a short unknown suffix, or a known
residue class such as the ROCA structure. Without such information there is no polynomial to build
and the method does not apply. Section 4.3 reproduces the stereotyped-message case on a 1024-bit key
with 78 unknown bits.</p>

<div class="box">
<h4>The distinction that matters</h4>
<p style="margin-bottom:0">"Coppersmith's attack factored a 2048-bit key" is never a correct
description. The correct description is: "the key generation leaked enough information that
Coppersmith's method could recover a factor in polynomial time". The mathematics did not get
stronger; the key got weaker.</p>
</div>
"""


def section3():
    return f"""
<h2 id="s3">3 · Encryption, signature, KEM and key-transport schemes <span class="tag">Area 3 · Deliverable C</span></h2>

<p>The RSA primitive is a permutation. Everything a protocol actually needs — confidentiality,
authenticity, key establishment — is built by wrapping that permutation in an encoding. The encodings
have different goals, different security notions, and different failure modes. Conflating them is the
second most common error in RSA discussions, after conflating a padding break with factoring.</p>

<h3>3.1 Four different objects</h3>
<table>
<tr><th style="width:16%">Object</th><th style="width:26%">Goal</th><th style="width:20%">Security notion</th>
<th>RSA realisation</th></tr>
<tr><td><strong>Public-key encryption</strong></td><td>Confidentiality of a message to a key holder.</td>
<td>IND-CPA, IND-CCA2</td><td>RSAES-OAEP, RSAES-PKCS1-v1_5</td></tr>
<tr><td><strong>Digital signature</strong></td><td>Authenticity and non-repudiation of a message.</td>
<td>EUF-CMA</td><td>RSASSA-PSS, RSASSA-PKCS1-v1_5</td></tr>
<tr><td><strong>Key encapsulation (KEM)</strong></td><td>Agree on a random symmetric key.</td>
<td>IND-CCA2 (as a KEM)</td><td>RSA-KEM</td></tr>
<tr><td><strong>Key transport</strong></td><td>One party chooses the key and sends it encrypted.</td>
<td>IND-CCA2 (as encryption)</td><td>TLS ≤1.2 RSA key exchange (removed in TLS 1.3)</td></tr>
</table>

<p>A KEM and a key-transport scheme look similar but differ in who chooses the key. In a KEM the
sender derives the key from a random value that only the recipient can recover, and both sides run a
KDF over it; in key transport the sender picks the key directly. The distinction matters because
key-transport constructions inherit the padding behaviour of the underlying encryption scheme, while
a KEM can be built so that there is no padding to leak.</p>

<h3>3.2 Comparison</h3>
<table>
<tr><th style="width:20%">Scheme</th><th style="width:12%">Type</th><th style="width:18%">Security</th>
<th style="width:18%">Assumption / model</th><th>Principal failure mode</th></tr>
<tr><td><strong>RSAES-OAEP</strong></td><td>Encryption</td><td>{pill("IND-CCA2", "ok")}</td>
<td>ROM (FO / Cramer-Shoup)</td><td>Manger's attack if the decoder leaks whether the leading byte is
zero; otherwise sound.</td></tr>
<tr><td><strong>RSAES-PKCS1-v1_5</strong></td><td>Encryption</td><td>{pill("NOT CCA", "bad")}</td>
<td>None</td><td>Bleichenbacher 1998; ROBOT 2017; still found in the wild.</td></tr>
<tr><td><strong>RSASSA-PSS</strong></td><td>Signature</td><td>{pill("EUF-CMA", "ok")}</td>
<td>ROM</td><td>Salt-length and parameter mismatches; no known practical forgery.</td></tr>
<tr><td><strong>RSASSA-PKCS1-v1_5</strong></td><td>Signature</td><td>{pill("EUF-CMA", "warn")}</td>
<td>ROM, strict parsing</td><td>Bleichenbacher 2006 forgery with <i>e</i>=3 when the verifier accepts
trailing garbage.</td></tr>
<tr><td><strong>RSA-KEM</strong></td><td>KEM</td><td>{pill("IND-CCA2", "ok")}</td><td>ROM</td>
<td>Almost none at the scheme level; requires a KDF and a correct ciphertext check.</td></tr>
<tr><td><strong>RSA-OAEP + AES-GCM</strong></td><td>Hybrid</td><td>{pill("IND-CCA2", "ok")}</td>
<td>ROM + AEAD</td><td>Key-wrap errors; nonce reuse in the DEM.</td></tr>
<tr><td><strong>TLS RSA key exchange</strong></td><td>Key transport</td><td>{pill("DEPRECATED", "bad")}</td>
<td>—</td><td>Bleichenbacher/ROBOT; removed from TLS 1.3 precisely for this reason.</td></tr>
</table>

<h3>3.3 RSAES-OAEP</h3>
<p>OAEP encodes a message <i>M</i> as <i>EM</i> = 0x00 ‖ maskedSeed ‖ maskedDB, where the data block
contains a hash of the label, zero padding, a 0x01 separator, and <i>M</i>. Two MGF1 masks make the
encoding behave like a random oracle. The maximum message length is <i>k</i> − 2<i>h</i> − 2 bytes;
for a 2048-bit modulus with SHA-256 that is 190 bytes, which is why OAEP is used to wrap a symmetric
key rather than to encrypt data directly.</p>
<p>The security proof (Fujisaki–Okamoto, and the earlier Cramer–Shoup analysis) gives IND-CCA2 in the
random oracle model. The practical caveat is that the proof assumes the decoder's behaviour is
indistinguishable across all failure cases. Implementations that return distinct errors for "leading
byte wrong" and "hash mismatch" enable Manger's 2001 attack, which recovers the plaintext in about
<i>k</i> queries using only a comparison oracle. Our reproduction in §4.8 confirms that the leak is a
single bit.</p>

<h3>3.4 RSAES-PKCS1-v1_5</h3>
<p>The encoding is 0x00 ‖ 0x02 ‖ PS ‖ 0x00 ‖ M with at least eight nonzero padding bytes. It has no
security proof and is not IND-CCA2: Bleichenbacher's 1998 attack turns a padding-validity oracle into
full plaintext recovery in roughly 2<sup>16</sup> queries for a random ciphertext. The 2017 ROBOT
study found the same behaviour in major TLS stacks nineteen years later. RFC 8017 still specifies the
scheme for compatibility, and every current profile recommends against it for new designs.</p>

<h3>3.5 RSASSA-PSS and RSASSA-PKCS1-v1_5</h3>
<p>PSS is randomised: the message hash is combined with a random salt, and the verification equation
checks a masked structure. It has a tight-ish EUF-CMA reduction in the random oracle model and no
known practical forgery. PKCS#1 v1.5 signatures are deterministic and rely on strict parsing of the
EMSA structure; Bleichenbacher's 2006 result forgeries signatures with <i>e</i> = 3 against verifiers
that accept arbitrary trailing data after the digest. Both remain acceptable when implemented
strictly; PSS is the safer default for new systems.</p>

<h3>3.6 RSA-KEM and hybrid encryption</h3>
<p>RSA-KEM avoids padding entirely: the sender picks a random <i>z</i> ∈ [1, <i>n</i>−1], sends
<i>c</i> = <i>z</i><sup><i>e</i></sup>, and both sides derive the key as KDF(<i>z</i>). Because the
recipient re-derives <i>z</i> exactly and checks the ciphertext, there is no partial-information
channel of the kind that Bleichenbacher exploits. The construction is the simplest of the family to
implement correctly, and it is our recommendation when RSA must be retained.</p>
<p>In practice RSA is never used to encrypt bulk data. The standard pattern is KEM/DEM: RSA-KEM or
RSA-OAEP establishes a 256-bit key, and an AEAD such as AES-GCM or ChaCha20-Poly1305 protects the
payload. This is also the structure that post-quantum migration preserves: ML-KEM replaces the KEM,
and the DEM is unchanged.</p>

<p><strong>The recommendation is about the construction, not our code.</strong> The <code>kem_encapsulate</code> and
<code>kem_decapsulate</code> functions in <code>rsa_lib.py</code> are a teaching implementation: a bare SHA-256 over the encoded
integer, no domain separation, no rejection of out-of-range ciphertexts, no conformance testing
against ISO 18033-2 or RFC 5990. It is sufficient to demonstrate why removing the padding removes the
oracle, and nothing more. A deployed KEM needs a standardized KDF, input validation, constant-time
handling, and interoperability tests; the IND-CCA2 argument for RSA-KEM is a result about the
<em>scheme</em> in the random-oracle model, and does not transfer to an implementation merely because
it has the same shape.</p>

<h3>3.7 Verdict for the scheme layer</h3>
<div class="box box-ok">
<h4>If RSA must be used in 2026</h4>
<p style="margin-bottom:0">Use RSA-KEM or RSA-OAEP for key establishment, RSASSA-PSS for signatures,
moduli of at least 3072 bits for new systems, and never RSAES-PKCS1-v1_5 or TLS RSA key exchange.
Treat every decryption failure as a single, indistinguishable error, and prefer a design in which
there is no padding to leak at all.</p>
</div>
"""
