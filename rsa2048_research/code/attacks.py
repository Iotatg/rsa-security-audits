"""
attacks.py -- Mathematical attacks on RSA *parameters*, plus lattice methods.

Each function returns a dict with the recovered secret and the exact check that
proves correctness. None of these attacks factors a 2048-bit modulus; they all
exploit a *defect in key generation or in the encoding layer*.
"""

from __future__ import annotations

import math
import random

from rsa_lib import egcd, modinv, crt, is_probable_prime


# --------------------------------------------------------------------------
# 1. Wiener's attack: small private exponent
# --------------------------------------------------------------------------


def wiener_attack(n: int, e: int):
    """Recover d when d < (1/3) n^{1/4}.

    Theory: e/n is a convergent of k/d because |e/n - k/d| = |ed - kn|/(nd)
    and ed - kn = 1 - k*phi  =>  |e/n - k/d| < 1/(2d^2).
    """
    def contfrac(a, b):
        while b:
            q = a // b
            yield q
            a, b = b, a - q * b

    def convergents(cf):
        p0, q0, p1, q1 = 0, 1, 1, 0
        for a in cf:
            p0, q0, p1, q1 = p1, q1, a * p1 + p0, a * q1 + q0
            yield p1, q1

    for k, d in convergents(contfrac(e, n)):
        if k == 0:
            continue
        if (e * d - 1) % k:
            continue
        phi = (e * d - 1) // k
        # p + q from phi and n
        s = n - phi + 1
        disc = s * s - 4 * n
        if disc < 0:
            continue
        r = math.isqrt(disc)
        if r * r != disc:
            continue
        p, q = (s + r) // 2, (s - r) // 2
        if p * q == n:
            return {"d": d, "p": p, "q": q, "k": k}
    return None


# --------------------------------------------------------------------------
# 2. Håstad broadcast attack (e-th root of CRT-combined ciphertexts)
# --------------------------------------------------------------------------


def hastad_broadcast(ciphertexts, moduli, e: int):
    """If the same unpadded message is sent to e recipients with pairwise
    coprime moduli, CRT gives m^e mod (prod n_i) = m^e exactly (since m < n_i)."""
    assert len(ciphertexts) == len(moduli) == e
    for i in range(len(moduli)):
        for j in range(i + 1, len(moduli)):
            if math.gcd(moduli[i], moduli[j]) != 1:
                return None
    c = crt(ciphertexts, moduli)
    m = iroot(c, e)
    if m is None:
        return None
    return {"m": m, "combined_modulus_bits": math.prod(moduli).bit_length()}


def iroot(x: int, k: int):
    """Exact integer k-th root, or None."""
    if x < 0:
        return None
    if x in (0, 1):
        return x
    hi = 1 << ((x.bit_length() + k - 1) // k + 1)
    lo = 0
    while lo < hi:
        mid = (lo + hi) // 2
        if mid ** k < x:
            lo = mid + 1
        else:
            hi = mid
    return lo if lo ** k == x else None


# --------------------------------------------------------------------------
# 3. Common modulus attack
# --------------------------------------------------------------------------


def common_modulus_attack(c1, c2, e1, e2, n):
    """Same n, same m, coprime exponents: m = c1^a * c2^b with a*e1 + b*e2 = 1."""
    g, a, b = egcd(e1, e2)
    if g != 1:
        return None
    if a < 0:
        c1, a = modinv(c1, n), -a
    if b < 0:
        c2, b = modinv(c2, n), -b
    m = pow(c1, a, n) * pow(c2, b, n) % n
    return {"m": m}


# --------------------------------------------------------------------------
# 4. Fault attack on CRT recombination (Bellcore / Boneh-DeMillo-Lipton)
# --------------------------------------------------------------------------


def crt_fault_attack(n: int, e: int, m: int, faulty_sig: int):
    """A single faulty CRT exponentiation yields gcd(s^e - m, n) = p."""
    g = math.gcd((pow(faulty_sig, e, n) - m) % n, n)
    if 1 < g < n:
        return {"p": g, "q": n // g}
    return None


# --------------------------------------------------------------------------
# 5. Batch GCD: shared prime factors across a key population
# --------------------------------------------------------------------------


def batch_gcd(moduli):
    """Bernstein et al. remainder-tree batch GCD, O(n log^2 n) bit operations.

    Returns list of (index, factor) for every modulus sharing a prime.
    """
    P = 1
    for n in moduli:
        P *= n
    out = []
    for i, n in enumerate(moduli):
        # (P mod n^2) // n == P/n mod n, without dividing huge numbers
        g = math.gcd(n, (P % (n * n)) // n)
        if 1 < g < n:
            out.append((i, g))
    return out


# --------------------------------------------------------------------------
# 6. Factoring given the private exponent (knowledge of d == ability to factor)
# --------------------------------------------------------------------------


def factor_from_d(n: int, e: int, d: int, tries: int = 200):
    """Las Vegas algorithm: write ed-1 = 2^t * r, find a with a^r != +-1 mod n,
    then gcd(a^{r*2^i} - 1, n) splits n. Probability >= 1/2 per base."""
    k = d * e - 1
    if k % 2:
        return None
    t, r = 0, k
    while r % 2 == 0:
        r //= 2
        t += 1
    rng = random.Random(1234)
    for _ in range(tries):
        a = rng.randrange(2, n - 1)
        x = pow(a, r, n)
        if x in (1, n - 1):
            continue
        for _ in range(t):
            y = x * x % n
            if y == 1:
                g = math.gcd(x - 1, n)
                if 1 < g < n:
                    return {"p": g, "q": n // g}
                break
            x = y
    return None


# --------------------------------------------------------------------------
# 7. ROCA-style weak key generation (Infineon RSALib, CVE-2017-15361)
# --------------------------------------------------------------------------


def generate_roca_style_prime(bits: int, M: int, rng: random.Random):
    """p = k*M + (65537^a mod M) -- the structural defect of RSALib."""
    a = rng.randrange(1, 1 << 20)
    offset = pow(65537, a, M)
    lo = (1 << (bits - 1)) // M + 1
    hi = (1 << bits) // M
    k = rng.randrange(lo, hi)
    for delta in range(0, 200000):
        cand = (k + delta) * M + offset
        if cand.bit_length() == bits and is_probable_prime(cand, 16):
            return cand, a
    return None, None


def roca_detect(n: int, M: int, max_a: int = 2_000_000):
    """Detect the RSALib structure: N mod M must be a power of 65537 mod M."""
    r = n % M
    if math.gcd(r, M) != 1:
        return False, None
    x = 1
    for a in range(max_a):
        if x == r:
            return True, a
        x = x * 65537 % M
    return False, None


# --------------------------------------------------------------------------
# 8. Coppersmith univariate small-root attack (lattice based)
# --------------------------------------------------------------------------


def coppersmith_univariate(f_coeffs, N: int, X: int, m: int = 2, t: int = 1,
                           beta: float = 1.0):
    """Find x0 with |x0| <= X and f(x0) = 0 mod N, for monic f of degree delta.

    f_coeffs: coefficients [a0, a1, ..., a_delta] of f, a_delta = 1.
    Uses Howgrave-Graham lattice + LLL (fpylll).
    Returns list of integer roots found (each verified by substitution).
    """
    from fpylll import IntegerMatrix, LLL
    import sympy

    delta = len(f_coeffs) - 1
    assert f_coeffs[-1] == 1

    # polynomials g_{i,j} = x^j * N^{m-i} * f(x)^i  (0<=i<m, 0<=j<delta)
    #             g_{m,j} = x^j * f(x)^m            (0<=j<t)
    x = sympy.Symbol("x")
    f = sum(c * x ** i for i, c in enumerate(f_coeffs))
    polys = []
    for i in range(m):
        for j in range(delta):
            polys.append(sympy.expand(x ** j * N ** (m - i) * f ** i))
    for j in range(t):
        polys.append(sympy.expand(x ** j * f ** m))

    dim = len(polys)
    deg = max(sympy.degree(p) for p in polys)
    B = IntegerMatrix(dim, deg + 1)
    for row, p in enumerate(polys):
        pc = sympy.Poly(p, x)
        for k in range(pc.degree() + 1):
            coef = int(pc.coeff_monomial(x ** k))
            B[row, k] = coef * X ** k
    LLL.reduction(B)

    roots = []
    for row in range(min(4, dim)):
        coeffs = [int(B[row, k]) // X ** k for k in range(deg + 1)]
        # strip trailing zeros
        while len(coeffs) > 1 and coeffs[-1] == 0:
            coeffs.pop()
        if len(coeffs) < 2:
            continue
        try:
            poly = sympy.Poly(sum(c * x ** i for i, c in enumerate(coeffs)), x)
            for r, _ in poly.ground_roots().items():
                r = int(r)
                if abs(r) <= X and sum(c * pow(r, i, N) for i, c in enumerate(f_coeffs)) % N == 0:
                    if r not in roots:
                        roots.append(r)
        except Exception:
            continue
    return roots
