"""
impl_security.py -- Implementation-level attacks, reproduced in a controlled setting.

Everything here attacks the *implementation* (padding, timing, RNG, fault
injection). None of it factors a large modulus, and the report says so
explicitly: a padding oracle recovers one plaintext, not the private key.
"""

from __future__ import annotations

import hashlib
import math
import random
import statistics
import time

from rsa_lib import (RSAPrivateKey, RSAPublicKey, generate_keypair, modinv,
                     oaep_encode, oaep_decode, pkcs1v15_encode, rsaep, rsadp)


# ==========================================================================
# 1. Bleichenbacher '98 -- adaptive chosen-ciphertext attack on PKCS#1 v1.5
# ==========================================================================


def _ceil_div(a: int, b: int) -> int:
    return -((-a) // b)


class PKCS1v15Oracle:
    """A decryption oracle that leaks one bit: 'is this a valid PKCS#1 v1.5
    ciphertext?'. This is exactly what a TLS server leaks when it distinguishes
    padding errors from other errors."""

    def __init__(self, priv: RSAPrivateKey):
        self.priv = priv
        self.n = priv.n
        self.k = priv.k
        self.B = 1 << (8 * (self.k - 2))
        self.queries = 0

    def __call__(self, c: int) -> bool:
        self.queries += 1
        em = rsadp(self.priv, c).to_bytes(self.k, "big")
        return em[0] == 0 and em[1] == 2


def _merge(intervals):
    if not intervals:
        return []
    intervals.sort()
    merged = [list(intervals[0])]
    for a, b in intervals[1:]:
        if a <= merged[-1][1] + 1:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    return merged


def bleichenbacher_attack(pub: RSAPublicKey, priv: RSAPrivateKey, c: int,
                          max_iters: int = 200_000):
    """Full Bleichenbacher (1998) attack against PKCS#1 v1.5 encryption.

    Oracle: "does this ciphertext decrypt to a conformant EME-PKCS1-v1_5
    block?" -- exactly the bit that a TLS server leaks when it returns a
    padding error instead of a generic decryption error.

    Returns (recovered_m, stats); recovered_m is None if the attack failed.
    """
    n, e, k = pub.n, pub.e, pub.k
    B = 1 << (8 * (k - 2))
    oracle = PKCS1v15Oracle(priv)
    t0 = time.perf_counter()

    # --- Step 1: blinding (s0 = 1 is legal if c is already conformant) ----
    s0 = 1
    if not oracle(c):
        while True:
            s0 = random.randrange(2, n)
            if oracle(c * pow(s0, e, n) % n):
                break
    c0 = c * pow(s0, e, n) % n

    # --- Step 2: smallest s1 >= n/(3B) with a conformant c0*s1^e ----------
    s = _ceil_div(n, 3 * B)
    while not oracle(c0 * pow(s, e, n) % n):
        s += 1
    s_prev = s

    # --- Step 3: initial set of intervals for m --------------------------
    M = []
    for r in range(0, (3 * B * s) // n + 2):
        lo = _ceil_div(2 * B + r * n, s)
        hi = (3 * B - 1 + r * n) // s
        lo, hi = max(lo, 2 * B), min(hi, 3 * B - 1)
        if lo <= hi:
            M.append([lo, hi])
    M = _merge(M)

    def narrow(M, s):
        out = []
        for a, b in M:
            rmin = max(0, _ceil_div(a * s - 3 * B + 1, n))
            rmax = (b * s - 2 * B) // n
            for r in range(rmin, rmax + 1):
                lo = _ceil_div(2 * B + r * n, s)
                hi = (3 * B - 1 + r * n) // s
                lo, hi = max(lo, a), min(hi, b)
                if lo <= hi:
                    out.append([lo, hi])
        return _merge(out)

    iters = 0
    while not (len(M) == 1 and M[0][0] == M[0][1]):
        iters += 1
        if iters > max_iters or not M:
            return None, {"error": "iteration limit / empty set",
                          "queries": oracle.queries, "iterations": iters}

        if len(M) > 1:
            s = s_prev + 1
            while not oracle(c0 * pow(s, e, n) % n):
                s += 1
        else:
            a, b = M[0]
            r = _ceil_div(2 * (b * s_prev - 2 * B), n)
            while True:
                s = _ceil_div(2 * B + r * n, b)
                if s <= (3 * B - 1 + r * n) // a:
                    if oracle(c0 * pow(s, e, n) % n):
                        break
                r += 1
                if r > 4 * n:
                    return None, {"error": "r overflow", "queries": oracle.queries}
        M = narrow(M, s)
        s_prev = s

    m = M[0][0] * modinv(s0, n) % n
    ok = pow(m, e, n) == c
    return (m if ok else None), {
        "queries": oracle.queries,
        "iterations": iters,
        "wall_s": round(time.perf_counter() - t0, 3),
        "verified": ok,
        "modulus_bits": n.bit_length(),
    }


# ==========================================================================
# 2. Timing leakage: operation-count model (not a physical measurement)
# ==========================================================================


def modexp_branchy(base: int, exp: int, mod: int) -> int:
    """Square-and-multiply with a data-dependent branch. Operation count
    depends on the Hamming weight of the secret exponent."""
    result = 1
    for bit in bin(exp)[2:]:
        result = result * result % mod
        if bit == "1":
            result = result * base % mod
    return result


def modexp_branchy_count(exp: int) -> int:
    return (exp.bit_length() - 1) + bin(exp).count("1")


def modexp_ladder(base: int, exp: int, mod: int) -> int:
    """Montgomery ladder: one squaring + one multiplication per bit, always."""
    r0, r1 = 1, base % mod
    for bit in bin(exp)[2:]:
        if bit == "1":
            r0 = r0 * r1 % mod
            r1 = r1 * r1 % mod
        else:
            r1 = r0 * r1 % mod
            r0 = r0 * r0 % mod
    return r0


def timing_leak_experiment(n_exponents: int = 400, bits: int = 512, seed: int = 7):
    """Correlation between Hamming weight and modular-multiplication count."""
    rng = random.Random(seed)
    exps = [rng.getrandbits(bits) | (1 << (bits - 1)) for _ in range(n_exponents)]
    branchy = [modexp_branchy_count(x) for x in exps]
    ladder = [2 * bits] * n_exponents

    def pearson(a, b):
        ma, mb = statistics.mean(a), statistics.mean(b)
        num = sum((x - ma) * (y - mb) for x, y in zip(a, b))
        den = math.sqrt(sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b))
        return num / den if den else 0.0

    hw = [bin(x).count("1") for x in exps]
    return {
        "n": n_exponents,
        "pearson_hamming_vs_multcount": round(pearson(hw, branchy), 4),
        "branchy_ops_min": min(branchy),
        "branchy_ops_max": max(branchy),
        "branchy_ops_spread_pct": round(100 * (max(branchy) - min(branchy)) / max(branchy), 2),
        "ladder_ops_unique": sorted(set(ladder)),
        "note": "Operation counts, not wall-clock. Physical timing attacks require "
                "measurement on the target device (Kocher 1996; Brumley-Boneh 2003).",
    }


# ==========================================================================
# 3. Weak randomness: Debian-style entropy collapse and shared primes
# ==========================================================================


def debian_style_population(n_keys: int = 300, seed_bits: int = 10,
                            key_bits: int = 256, seed: int = 42):
    """Model the 2006-2008 Debian OpenSSL bug.

    The PRNG was seeded only from the process ID, so the prime-generation
    stream had at most 2^15 distinct states per architecture. We model the
    essential structure: p depends only on a low-entropy seed, while q comes
    from a healthy source (as when different processes/architectures diverge).
    Consequence: every pair of keys drawn from the same seed shares p.
    """
    from rsa_lib import is_probable_prime, gen_prime

    rng = random.Random(seed)

    def prime_from_seed(s, bits):
        r = random.Random(s)
        while True:
            cand = r.getrandbits(bits) | (1 << (bits - 1)) | 1
            if is_probable_prime(cand, 16):
                return cand

    cache = {}
    pool = []
    for _ in range(n_keys):
        s = rng.randrange(1 << seed_bits)          # only 2^seed_bits states
        if s not in cache:
            cache[s] = prime_from_seed(s, key_bits // 2)
        p = cache[s]
        q = gen_prime(key_bits // 2)
        while q == p:
            q = gen_prime(key_bits // 2)
        pool.append(p * q)
    return pool


def shared_prime_population(n_keys: int = 400, bits: int = 256, n_shared: int = 6,
                            seed: int = 11):
    """A population of otherwise well-generated keys in which `n_shared` keys
    were produced by a cloned RNG state, so they all share one prime."""
    from rsa_lib import gen_prime
    rng = random.Random(seed)
    common = gen_prime(bits // 2)
    keys = []
    for i in range(n_keys):
        p = common if i < n_shared else gen_prime(bits // 2)
        q = gen_prime(bits // 2)
        while q == p:
            q = gen_prime(bits // 2)
        keys.append(p * q)
    return keys


# ==========================================================================
# 4. OAEP error-path oracle (Manger 2001) -- analytic description + toy check
# ==========================================================================


def manger_oracle_demo(bits: int = 512):
    """Show that a single bit of leakage ('is the OAEP-decoded integer < B?')
    is enough to recover the plaintext in ~k queries. Here we only verify the
    oracle's discriminating power; the full search is Bleichenbacher's
    multiplicative-blinding idea applied to OAEP."""
    pub, priv = generate_keypair(bits)
    msg = b"attack at dawn"
    em = oaep_encode(msg, pub.k)
    m = int.from_bytes(em, "big")
    c = rsaep(pub, m)
    B = 1 << (8 * (pub.k - 1))
    # A faulty implementation distinguishes "first byte != 0" from other errors.
    leaked = rsadp(priv, c) < B
    return {
        "modulus_bits": bits,
        "oaep_leading_zero_byte": leaked,
        "note": "Manger's attack needs ~k chosen ciphertexts (k = modulus bytes); "
                "the leak is one comparison, not a full padding check.",
    }
