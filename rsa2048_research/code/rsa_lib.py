"""
rsa_lib.py -- Self-contained RSA implementation for research and audit.

Design goals
------------
1. No dependency on any cryptographic library, so every step is auditable.
2. Correctness over speed: this is a reference implementation, not production code.
3. Explicit separation of the *primitive* (RSAEP/RSADP) from the *encoding*
   (OAEP, PKCS#1 v1.5, PSS), because most real-world breaks live in the
   encoding layer, not in the primitive.

WARNING: Educational code. Not constant-time. Not for production use.
"""

from __future__ import annotations

import hashlib
import math
import random
import secrets

# --------------------------------------------------------------------------
# Randomness source
# --------------------------------------------------------------------------
#
# Key generation must be cryptographically random in ordinary use, but the
# experiment harness needs runs that can be reproduced bit for bit. Both
# requirements are met by one indirection: the default backend is `secrets`,
# and calling RNG.seed(n) swaps in a deterministic stream for a test run.
#
# This is a testing convenience, not a security feature. A seeded RNG is
# never appropriate for real key material.


class _RandomSource:
    """Either a cryptographic RNG or a reproducible one, behind one API."""

    def __init__(self):
        self._r = None

    def seed(self, s):
        """Switch to a deterministic stream. Pass None to restore `secrets`."""
        self._r = None if s is None else random.Random(s)
        return self

    @property
    def deterministic(self):
        return self._r is not None

    def randbits(self, k):
        return self._r.getrandbits(k) if self._r else secrets.randbits(k)

    def randbelow(self, n):
        return self._r.randrange(n) if self._r else secrets.randbelow(n)

    def token_bytes(self, n):
        if self._r is None:
            return secrets.token_bytes(n)
        return bytes(self._r.getrandbits(8) for _ in range(n))

    def choice(self, seq):
        return self._r.choice(seq) if self._r else secrets.choice(seq)


RNG = _RandomSource()


# --------------------------------------------------------------------------
# Number theory primitives
# --------------------------------------------------------------------------


def egcd(a: int, b: int):
    """Extended Euclidean algorithm. Returns (g, x, y) with a*x + b*y = g."""
    old_r, r = a, b
    old_s, s = 1, 0
    old_t, t = 0, 1
    while r:
        q = old_r // r
        old_r, r = r, old_r - q * r
        old_s, s = s, old_s - q * s
        old_t, t = t, old_t - q * t
    return old_r, old_s, old_t


def modinv(a: int, m: int) -> int:
    g, x, _ = egcd(a % m, m)
    if g != 1:
        raise ValueError("not invertible")
    return x % m


def crt_pair(a1: int, m1: int, a2: int, m2: int) -> int:
    """Chinese Remainder Theorem for two coprime moduli."""
    _, inv, _ = egcd(m1, m2)
    return (a1 + m1 * ((a2 - a1) * inv % m2)) % (m1 * m2)


def crt(rems, mods):
    """CRT for a list of pairwise coprime moduli."""
    M = math.prod(mods)
    x = 0
    for a, m in zip(rems, mods):
        Mi = M // m
        x += a * Mi * modinv(Mi, m)
    return x % M


_SMALL_PRIMES = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47,
                 53, 59, 61, 67, 71, 73, 79, 83, 89, 97, 101, 103, 107,
                 109, 113, 127, 131, 137, 139, 149, 151, 157, 163, 167, 173]


def is_probable_prime(n: int, rounds: int = 32) -> bool:
    """Miller-Rabin. For n < 3.3e24 the first 13 primes are a deterministic set."""
    if n < 2:
        return False
    for p in _SMALL_PRIMES:
        if n == p:
            return True
        if n % p == 0:
            return False

    d, s = n - 1, 0
    while d % 2 == 0:
        d //= 2
        s += 1

    def witness(a: int) -> bool:  # True if a is a Miller-Rabin witness (composite)
        x = pow(a, d, n)
        if x == 1 or x == n - 1:
            return False
        for _ in range(s - 1):
            x = x * x % n
            if x == n - 1:
                return False
        return True

    # Deterministic bases for small n, random otherwise.
    bases = list(_SMALL_PRIMES) if n < 3_317_044_064_679_887_385_961_981 else \
        [RNG.randbelow(n - 3) + 2 for _ in range(rounds)]
    return not any(witness(a) for a in bases if a % n)


def gen_prime(bits: int, e: int = 65537) -> int:
    """Generate a random prime of exactly `bits` bits with gcd(e, p-1) = 1."""
    while True:
        cand = RNG.randbits(bits) | (1 << (bits - 1)) | 1
        if math.gcd(cand - 1, e) != 1:
            continue
        if is_probable_prime(cand):
            return cand


# --------------------------------------------------------------------------
# Key generation and the raw RSA primitive
# --------------------------------------------------------------------------


class RSAPrivateKey:
    def __init__(self, n, e, d, p, q):
        self.n, self.e, self.d, self.p, self.q = n, e, d, p, q
        self.dp, self.dq = d % (p - 1), d % (q - 1)
        self.qinv = modinv(q, p)
        self.k = (n.bit_length() + 7) // 8

    def __repr__(self):
        return f"RSAPrivateKey({self.n.bit_length()} bits)"


class RSAPublicKey:
    def __init__(self, n, e):
        self.n, self.e = n, e
        self.k = (n.bit_length() + 7) // 8

    def __repr__(self):
        return f"RSAPublicKey({self.n.bit_length()} bits)"


def generate_keypair(bits: int = 1024, e: int = 65537):
    """Generate an RSA key pair. bits is the modulus size."""
    while True:
        p = gen_prime(bits // 2, e)
        q = gen_prime(bits - bits // 2, e)
        if p == q:
            continue
        n = p * q
        if n.bit_length() != bits:
            continue
        lam = (p - 1) * (q - 1) // math.gcd(p - 1, q - 1)  # Carmichael lambda
        if math.gcd(e, lam) != 1:
            continue
        d = modinv(e, lam)
        # Reject the rare case where the CRT inverse degenerates.
        if d == 0:
            continue
        return RSAPublicKey(n, e), RSAPrivateKey(n, e, d, p, q)


def rsaep(pub: RSAPublicKey, m: int) -> int:
    """RSA encryption primitive: c = m^e mod n. Requires 0 <= m < n."""
    if not 0 <= m < pub.n:
        raise ValueError("message representative out of range")
    return pow(m, pub.e, pub.n)


def rsadp(priv: RSAPrivateKey, c: int) -> int:
    """RSA decryption primitive using CRT: m = c^d mod n."""
    if not 0 <= c < priv.n:
        raise ValueError("ciphertext representative out of range")
    m1 = pow(c, priv.dp, priv.p)
    m2 = pow(c, priv.dq, priv.q)
    h = (priv.qinv * (m1 - m2)) % priv.p
    return m2 + h * priv.q


def rsadp_plain(priv: RSAPrivateKey, c: int) -> int:
    """Decryption without CRT (used to cross-check the CRT path)."""
    return pow(c, priv.d, priv.n)


# --------------------------------------------------------------------------
# Encoding: EME-OAEP (RFC 8017 section 7.1)
# --------------------------------------------------------------------------


def mgf1(seed: bytes, length: int, hash_name: str = "sha256") -> bytes:
    h = getattr(hashlib, hash_name)
    hlen = h().digest_size
    out = b""
    counter = 0
    while len(out) < length:
        out += h(seed + counter.to_bytes(4, "big")).digest()
        counter += 1
    return out[:length]


def oaep_encode(msg: bytes, k: int, label: bytes = b"", hash_name: str = "sha256") -> bytes:
    h = getattr(hashlib, hash_name)
    hlen = h().digest_size
    if len(msg) > k - 2 * hlen - 2:
        raise ValueError("message too long")
    lhash = h(label).digest()
    ps = b"\x00" * (k - len(msg) - 2 * hlen - 2)
    db = lhash + ps + b"\x01" + msg
    seed = RNG.token_bytes(hlen)
    db_mask = mgf1(seed, k - hlen - 1, hash_name)
    masked_db = bytes(a ^ b for a, b in zip(db, db_mask))
    seed_mask = mgf1(masked_db, hlen, hash_name)
    masked_seed = bytes(a ^ b for a, b in zip(seed, seed_mask))
    return b"\x00" + masked_seed + masked_db


def oaep_decode(em: bytes, k: int, label: bytes = b"", hash_name: str = "sha256") -> bytes:
    h = getattr(hashlib, hash_name)
    hlen = h().digest_size
    if len(em) != k or k < 2 * hlen + 2 or em[0] != 0:
        raise ValueError("decryption error")
    masked_seed, masked_db = em[1:1 + hlen], em[1 + hlen:]
    seed = bytes(a ^ b for a, b in zip(masked_seed, mgf1(masked_db, hlen, hash_name)))
    db = bytes(a ^ b for a, b in zip(masked_db, mgf1(seed, k - hlen - 1, hash_name)))
    lhash = h(label).digest()
    if db[:hlen] != lhash:
        raise ValueError("decryption error")
    i = hlen
    while i < len(db) and db[i] == 0:
        i += 1
    if i == len(db) or db[i] != 1:
        raise ValueError("decryption error")
    return db[i + 1:]


def oaep_encrypt(pub: RSAPublicKey, msg: bytes, label: bytes = b"") -> bytes:
    em = oaep_encode(msg, pub.k, label)
    return rsaep(pub, int.from_bytes(em, "big")).to_bytes(pub.k, "big")


def oaep_decrypt(priv: RSAPrivateKey, ct: bytes, label: bytes = b"") -> bytes:
    c = int.from_bytes(ct, "big")
    em = rsadp(priv, c).to_bytes(priv.k, "big")
    return oaep_decode(em, priv.k, label)


# --------------------------------------------------------------------------
# Encoding: PKCS#1 v1.5 encryption (RFC 8017 section 7.2) -- legacy
# --------------------------------------------------------------------------


def pkcs1v15_encode(msg: bytes, k: int) -> bytes:
    if len(msg) > k - 11:
        raise ValueError("message too long")
    ps_len = k - len(msg) - 3
    ps = bytes(RNG.choice(range(1, 256)) for _ in range(ps_len))
    return b"\x00\x02" + ps + b"\x00" + msg


def pkcs1v15_decode(em: bytes) -> bytes:
    """Strict decoder: raises on malformed input, and -- crucially -- the error
    is assumed to be indistinguishable to the attacker (constant-time in theory)."""
    if len(em) < 11 or em[0] != 0 or em[1] != 2:
        raise ValueError("decryption error")
    i = 2
    while i < len(em) and em[i] != 0:
        i += 1
    if i < 10 or i >= len(em):
        raise ValueError("decryption error")
    return em[i + 1:]


def pkcs1v15_encrypt(pub: RSAPublicKey, msg: bytes) -> bytes:
    em = pkcs1v15_encode(msg, pub.k)
    return rsaep(pub, int.from_bytes(em, "big")).to_bytes(pub.k, "big")


def pkcs1v15_decrypt(priv: RSAPrivateKey, ct: bytes) -> bytes:
    em = rsadp(priv, int.from_bytes(ct, "big")).to_bytes(priv.k, "big")
    return pkcs1v15_decode(em)


# --------------------------------------------------------------------------
# Encoding: EMSA-PSS (RFC 8017 section 9.1) -- signatures
# --------------------------------------------------------------------------


def pss_encode(msg: bytes, em_bits: int, salt_len: int = 32, hash_name: str = "sha256") -> bytes:
    h = getattr(hashlib, hash_name)
    hlen = h().digest_size
    em_len = (em_bits + 7) // 8
    mhash = h(msg).digest()
    salt = RNG.token_bytes(salt_len)
    m_prime = b"\x00" * 8 + mhash + salt
    hh = h(m_prime).digest()
    ps = b"\x00" * (em_len - salt_len - hlen - 2)
    db = ps + b"\x01" + salt
    db_mask = mgf1(hh, em_len - hlen - 1, hash_name)
    masked_db = bytearray(a ^ b for a, b in zip(db, db_mask))
    # Clear the leftmost 8*em_len - em_bits bits.
    excess = 8 * em_len - em_bits
    if excess:
        masked_db[0] &= 0xFF >> excess
    return bytes(masked_db) + hh + b"\xbc"


def pss_verify(msg: bytes, em: bytes, em_bits: int, salt_len: int = 32,
               hash_name: str = "sha256") -> bool:
    h = getattr(hashlib, hash_name)
    hlen = h().digest_size
    em_len = (em_bits + 7) // 8
    if len(em) != em_len or em[-1] != 0xBC:
        return False
    masked_db, hh = em[:em_len - hlen - 1], em[em_len - hlen - 1:-1]
    excess = 8 * em_len - em_bits
    if excess and masked_db[0] >> (8 - excess):
        return False
    db_mask = mgf1(hh, em_len - hlen - 1, hash_name)
    db = bytearray(a ^ b for a, b in zip(masked_db, db_mask))
    if excess:
        db[0] &= 0xFF >> excess
    ps_len = em_len - hlen - salt_len - 2
    if any(db[i] != 0 for i in range(ps_len)) or db[ps_len] != 1:
        return False
    salt = bytes(db[len(db) - salt_len:])
    m_prime = b"\x00" * 8 + h(msg).digest() + salt
    return h(m_prime).digest() == hh


def pss_sign(priv: RSAPrivateKey, msg: bytes, salt_len: int = 32) -> bytes:
    em_bits = priv.n.bit_length() - 1
    em = pss_encode(msg, em_bits, salt_len)
    return rsadp(priv, int.from_bytes(em, "big")).to_bytes(priv.k, "big")


def pss_verify_sig(pub: RSAPublicKey, msg: bytes, sig: bytes, salt_len: int = 32) -> bool:
    em_bits = pub.n.bit_length() - 1
    em = rsaep(pub, int.from_bytes(sig, "big")).to_bytes(pub.k, "big")
    # RSAEP output may have a leading zero relative to em_len; trim.
    em = em[-((em_bits + 7) // 8):]
    return pss_verify(msg, em, em_bits, salt_len)


# --------------------------------------------------------------------------
# Encoding: EMSA-PKCS1-v1_5 signatures (RFC 8017 section 9.2) -- legacy
# --------------------------------------------------------------------------

DIGEST_INFO_PREFIX = {
    "sha256": bytes.fromhex("3031300d060960864801650304020105000420"),
}


def pkcs1v15_sign(priv: RSAPrivateKey, msg: bytes, hash_name: str = "sha256") -> bytes:
    h = getattr(hashlib, hash_name)
    t = DIGEST_INFO_PREFIX[hash_name] + h(msg).digest()
    if priv.k < len(t) + 11:
        raise ValueError("modulus too short")
    em = b"\x00\x01" + b"\xff" * (priv.k - len(t) - 3) + b"\x00" + t
    return rsadp(priv, int.from_bytes(em, "big")).to_bytes(priv.k, "big")


def pkcs1v15_verify(pub: RSAPublicKey, msg: bytes, sig: bytes, hash_name: str = "sha256") -> bool:
    h = getattr(hashlib, hash_name)
    t = DIGEST_INFO_PREFIX[hash_name] + h(msg).digest()
    em = rsaep(pub, int.from_bytes(sig, "big")).to_bytes(pub.k, "big")
    expected = b"\x00\x01" + b"\xff" * (pub.k - len(t) - 3) + b"\x00" + t
    return secrets.compare_digest(em, expected)


# --------------------------------------------------------------------------
# RSA-KEM (ISO 18033-2 style), the simplest safe construction
# --------------------------------------------------------------------------


def kem_encapsulate(pub: RSAPublicKey, length: int = 32):
    z = RNG.randbelow(pub.n - 1) + 1
    c = rsaep(pub, z)
    key = hashlib.sha256(z.to_bytes(pub.k, "big")).digest()[:length]
    return c, key


def kem_decapsulate(priv: RSAPrivateKey, c: int, length: int = 32) -> bytes:
    z = rsadp(priv, c)
    return hashlib.sha256(z.to_bytes(priv.k, "big")).digest()[:length]
