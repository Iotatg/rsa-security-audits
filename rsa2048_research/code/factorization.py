"""
factorization.py -- A laboratory of integer-factorization algorithms.

Every routine returns (factor, metadata). Nothing here is allowed to "guess":
each returned factor is checked by the caller with an exact division.

Algorithms implemented
----------------------
  trial division          O(pi(B))                 exact, exponential in log n
  Fermat                  O(|p-q|^2 / sqrt(n))    exact, depends on p ~ q
  Pollard rho (Brent)     O(n^{1/4}) heuristic     exact on success
  Pollard p-1             smooth p-1               exact on success
  ECM (Montgomery)        O(exp(sqrt(2 ln p ln ln p)))  exact on success
  Quadratic sieve         L_n[1/2, 1]              exact on success

GNFS is NOT implemented here (it is a multi-person-year engineering artifact).
Its cost is modelled analytically in scaling.py and calibrated against the
published records.
"""

from __future__ import annotations

import math
import random
import time

# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------


def primes_up_to(n: int):
    if n < 2:
        return []
    sieve = bytearray([1]) * (n + 1)
    sieve[0:2] = b"\x00\x00"
    for i in range(2, int(n ** 0.5) + 1):
        if sieve[i]:
            sieve[i * i::i] = bytearray(len(sieve[i * i::i]))
    return [i for i in range(n + 1) if sieve[i]]


def is_square(n: int) -> bool:
    if n < 0:
        return False
    r = math.isqrt(n)
    return r * r == n


def trial_division(n: int, bound: int = 100_000):
    for p in primes_up_to(min(bound, int(math.isqrt(n)) + 1)):
        if n % p == 0:
            return p, {"method": "trial division", "bound": bound}
    return None, {"method": "trial division", "bound": bound, "exhausted": True}


# --------------------------------------------------------------------------
# Fermat
# --------------------------------------------------------------------------


def fermat(n: int, max_iter: int = 1_000_000):
    """Find a = ceil(sqrt(n)), test a^2 - n for squareness.

    Works in O(|p-q|^2/sqrt(n)) steps. Catastrophic when p and q differ in
    their leading bits (the normal case for random RSA primes).
    """
    if n % 2 == 0:
        return 2, {"method": "Fermat", "iterations": 1}
    a = math.isqrt(n)
    if a * a < n:
        a += 1
    for i in range(max_iter):
        b2 = a * a - n
        if is_square(b2):
            b = math.isqrt(b2)
            f = a - b
            if 1 < f < n:
                return f, {"method": "Fermat", "iterations": i + 1}
        a += 1
    return None, {"method": "Fermat", "iterations": max_iter, "exhausted": True}


# --------------------------------------------------------------------------
# Pollard rho (Brent's improvement)
# --------------------------------------------------------------------------


def pollard_rho_brent(n: int, seed: int | None = None, max_iters: int = 5_000_000):
    """Brent's cycle-finding variant of Pollard rho.

    Heuristic complexity O(n^{1/4}) group operations, i.e. O(p^{1/2}) where p
    is the smallest prime factor. Memory O(1).
    """
    if n % 2 == 0:
        return 2, {"method": "Pollard rho (Brent)", "iterations": 0}
    if is_probable_prime_fast(n):
        return n, {"method": "Pollard rho (Brent)", "note": "input prime"}
    rng = random.Random(seed)
    while True:
        y, c, m = rng.randrange(1, n), rng.randrange(1, n), 128
        g = q = r = 1
        iters = 0
        while g == 1 and iters < max_iters:
            x = y
            for _ in range(r):
                y = (y * y + c) % n
            k = 0
            while k < r and g == 1:
                ys = y
                for _ in range(min(m, r - k)):
                    y = (y * y + c) % n
                    q = q * abs(x - y) % n
                g = math.gcd(q, n)
                k += m
                iters += m
            r *= 2
        if g == n:
            g = 1
            while g == 1:
                ys = (ys * ys + c) % n
                g = math.gcd(abs(x - ys), n)
        if 1 < g < n:
            return g, {"method": "Pollard rho (Brent)", "iterations": iters}
        if iters >= max_iters:
            return None, {"method": "Pollard rho (Brent)", "exhausted": True,
                          "iterations": iters}


def is_probable_prime_fast(n: int) -> bool:
    from rsa_lib import is_probable_prime
    return is_probable_prime(n, rounds=8)


# --------------------------------------------------------------------------
# Pollard p-1
# --------------------------------------------------------------------------


def pollard_pm1(n: int, B1: int = 100_000):
    """Stage-1 Pollard p-1. Succeeds iff p-1 is B1-smooth for some p | n."""
    a = 2
    for p in primes_up_to(B1):
        e = int(math.log(B1, p))
        a = pow(a, p ** e, n)
    g = math.gcd(a - 1, n)
    if 1 < g < n:
        return g, {"method": "Pollard p-1", "B1": B1}
    return None, {"method": "Pollard p-1", "B1": B1, "exhausted": True}


# --------------------------------------------------------------------------
# ECM -- Lenstra's elliptic curve method (Montgomery form, stage 1 only)
# --------------------------------------------------------------------------


def _mont_double(P, n, a24):
    X, Z = P
    u = (X + Z) % n
    v = (X - Z) % n
    u2, v2 = u * u % n, v * v % n
    t = (u2 - v2) % n
    return (u2 * v2 % n, t * (v2 + a24 * t) % n)


def _mont_add(P, Q, D, n):
    """Differential addition: P+Q given D = P-Q (all x-only)."""
    X1, Z1 = P
    X2, Z2 = Q
    Xd, Zd = D
    u = (X1 - Z1) * (X2 + Z2) % n
    v = (X1 + Z1) * (X2 - Z2) % n
    add, sub = (u + v) ** 2 % n, (u - v) ** 2 % n
    return (Zd * add % n, Xd * sub % n)


def _mont_ladder(k: int, P, n, a24):
    """Montgomery ladder: k*P in x-only coordinates. Constant operation count."""
    if k == 0:
        return (0, 0)
    R0, R1 = (1, 0), P  # identity is (1:0)
    for bit in bin(k)[2:]:
        if bit == "1":
            R0 = _mont_add(R0, R1, P, n)
            R1 = _mont_double(R1, n, a24)
        else:
            R1 = _mont_add(R0, R1, P, n)
            R0 = _mont_double(R0, n, a24)
    return R0


def ecm(n: int, B1: int = 10_000, curves: int = 20, seed: int = 0):
    """Lenstra ECM, stage 1. Expected cost O(exp(sqrt(2 ln p ln ln p))).

    The factor found is the smallest p | n whose curve order is B1-smooth
    for one of the sampled curves.
    """
    rng = random.Random(seed)
    for curve in range(curves):
        sigma = rng.randrange(6, n)
        u = (sigma * sigma - 5) % n
        v = 4 * sigma % n
        x, z = pow(u, 3, n), pow(v, 3, n)
        denom = 4 * pow(u, 3, n) * v % n
        g = math.gcd(denom, n)
        if g > 1:
            if g < n:
                return g, {"method": "ECM", "B1": B1, "curve": curve, "note": "degenerate"}
            continue
        a = ((v - u) ** 3 * (3 * u + v)) * pow(denom, -1, n) % n - 2
        a24 = (a + 2) * pow(4, -1, n) % n
        P = (x, z)
        for p in primes_up_to(B1):
            e = int(math.log(B1, p))
            P = _mont_ladder(p ** e, P, n, a24)
            if P[1] == 0:
                break
        g = math.gcd(P[1], n)
        if 1 < g < n:
            return g, {"method": "ECM", "B1": B1, "curve": curve}
    return None, {"method": "ECM", "B1": B1, "curves": curves, "exhausted": True}


# --------------------------------------------------------------------------
# Quadratic sieve
# --------------------------------------------------------------------------


def _tonelli(n: int, p: int) -> int:
    """Square root of n modulo odd prime p (p prime)."""
    n %= p
    if n == 0:
        return 0
    if p % 4 == 3:
        return pow(n, (p + 1) // 4, p)
    q, s = p - 1, 0
    while q % 2 == 0:
        q //= 2
        s += 1
    z = 2
    while pow(z, (p - 1) // 2, p) != p - 1:
        z += 1
    m, c, t, r = s, pow(z, q, p), pow(n, q, p), pow(n, (q + 1) // 2, p)
    while t != 1:
        i, t2 = 0, t
        while t2 != 1:
            t2 = t2 * t2 % p
            i += 1
            if i == m:
                raise ValueError("no root")
        b = pow(c, 1 << (m - i - 1), p)
        m, c = i, b * b % p
        t, r = t * c % p, r * b % p
    return r


def quadratic_sieve(n: int, B: int | None = None, block: int = 8192,
                    max_blocks: int = 4000, verbose: bool = False):
    """Self-initialising quadratic sieve with block sieving and GF(2) linear algebra.

    Q(x) = (x + ceil(sqrt n))^2 - n.  We look for Q(x) that is B-smooth,
    then combine relations so that every prime exponent is even.
    """
    if n % 2 == 0:
        return 2, {"method": "QS"}
    if is_square(n):
        return math.isqrt(n), {"method": "QS", "note": "perfect square"}
    ln = math.log(n)
    if B is None:
        B = max(500, int(math.exp(0.5 * math.sqrt(ln * math.log(ln)))))

    fb = [p for p in primes_up_to(B) if p == 2 or pow(n % p, (p - 1) // 2, p) in (1, 0)]
    roots = {}
    for p in fb:
        if p == 2:
            roots[2] = [n % 2]
        else:
            try:
                r = _tonelli(n % p, p)
                roots[p] = [r, (p - r) % p]
            except ValueError:
                pass
    fb = [p for p in fb if p in roots]

    x0 = math.isqrt(n) + 1
    relations = []  # (x, {p: e}, sign)
    target = len(fb) + 40
    blocks = 0
    t0 = time.perf_counter()

    while len(relations) < target and blocks < max_blocks:
        base = x0 + blocks * block
        vals = [(base + i) * (base + i) - n for i in range(block)]
        exps = [dict() for _ in range(block)]
        for p in fb:
            for r in roots[p]:
                start = (r - base) % p
                for idx in range(start, block, p):
                    v = vals[idx]
                    if v == 0:
                        continue
                    e = 0
                    while v % p == 0:
                        v //= p
                        e += 1
                    if e:
                        vals[idx] = v
                        exps[idx][p] = exps[idx].get(p, 0) + e
        for i in range(block):
            if vals[i] in (1, -1):
                sign = 1 if vals[i] == 1 else -1
                relations.append((base + i, exps[i], sign))
                if len(relations) >= target:
                    break
        blocks += 1

    if verbose:
        print(f"    QS: B={B}, |FB|={len(fb)}, relations={len(relations)}, "
              f"blocks={blocks}, {time.perf_counter()-t0:.2f}s")

    if len(relations) < len(fb) + 5:
        return None, {"method": "QS", "B": B, "relations": len(relations),
                      "exhausted": True}

    # --- GF(2) linear algebra -------------------------------------------
    prime_index = {p: i for i, p in enumerate(fb)}
    vecs = []
    for (x, exps, sign) in relations:
        v = 0
        for p, e in exps.items():
            if e & 1:
                v |= 1 << prime_index[p]
        if sign == -1:
            v |= 1 << len(fb)          # sign column
        vecs.append(v)

    basis = {}
    dependencies = []
    for idx, v in enumerate(vecs):
        cur, combo = v, 1 << idx
        while cur:
            pivot = cur.bit_length() - 1
            if pivot in basis:
                bv, bc = basis[pivot]
                cur ^= bv
                combo ^= bc
            else:
                basis[pivot] = (cur, combo)
                break
        if cur == 0:
            dependencies.append(combo)

    for dep in dependencies:
        idxs = [i for i in range(len(vecs)) if (dep >> i) & 1]
        X = 1
        total = {}
        neg = 0
        for i in idxs:
            X = X * relations[i][0] % n
            if relations[i][2] == -1:
                neg += 1
            for p, e in relations[i][1].items():
                total[p] = total.get(p, 0) + e
        if neg % 2:
            continue
        Y = 1
        for p, e in total.items():
            Y = Y * pow(p, e // 2, n) % n
        for cand in (math.gcd((X - Y) % n, n), math.gcd((X + Y) % n, n)):
            if 1 < cand < n:
                return cand, {"method": "QS", "B": B, "relations": len(relations),
                              "blocks": blocks,
                              "sieve_time_s": round(time.perf_counter() - t0, 3)}
    return None, {"method": "QS", "B": B, "relations": len(relations),
                  "note": "no non-trivial dependency"}


# --------------------------------------------------------------------------
# Driver
# --------------------------------------------------------------------------


def factor(n: int, method: str = "auto", **kw):
    """Factor n and return (factor, metadata). Caller must verify the division."""
    t0 = time.perf_counter()
    if method == "fermat":
        f, meta = fermat(n, **kw)
    elif method == "rho":
        f, meta = pollard_rho_brent(n, **kw)
    elif method == "pm1":
        f, meta = pollard_pm1(n, **kw)
    elif method == "ecm":
        f, meta = ecm(n, **kw)
    elif method == "qs":
        f, meta = quadratic_sieve(n, **kw)
    elif method == "trial":
        f, meta = trial_division(n, **kw)
    else:
        f, meta = None, {"method": "auto"}
        for name, fn, kwargs in (("trial", trial_division, {"bound": 10_000}),
                                 ("rho", pollard_rho_brent, {}),
                                 ("qs", quadratic_sieve, {})):
            f, meta = fn(n, **kwargs)
            if f and 1 < f < n:
                break
    meta["wall_s"] = round(time.perf_counter() - t0, 4)
    if f is not None and not (1 < f < n and n % f == 0):
        meta["invalid"] = True
    return f, meta
