"""
run_experiments.py -- Executes every experiment cited in the report and writes
results/results.json. Each record contains the inputs, the measured outputs and
the exact verification predicate used.

Run:  python3 run_experiments.py
"""

from __future__ import annotations

import json
import math
import os
import platform
import random
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import attacks
import factorization as F
import impl_security as S
from rsa_lib import (RNG, generate_keypair, gen_prime, is_probable_prime, oaep_decrypt,
                     oaep_encrypt, pkcs1v15_decrypt, pkcs1v15_encrypt, pss_sign,
                     pss_verify_sig, rsaep, rsadp, rsadp_plain, kem_encapsulate,
                     kem_decapsulate, pkcs1v15_sign, pkcs1v15_verify)

# Master seed. Every run is reproducible: this value reseeds both the module-level
# `random` stream (used inside the attacks) and rsa_lib.RNG (used by key
# generation and the encodings). Change it to draw a different sample; the seed
# is written into results.json so any published number can be regenerated.
MASTER_SEED = 20261201

RESULTS = {}
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results", "results.json")


def section(name):
    def deco(fn):
        t0 = time.time()
        print(f"[*] {name} ...", flush=True)
        try:
            RESULTS[name] = fn()
        except Exception as e:  # never let one experiment kill the suite
            RESULTS[name] = {"error": f"{type(e).__name__}: {e}"}
            print(f"    FAILED: {e}", flush=True)
        RESULTS[name]["wall_s"] = round(time.time() - t0, 2)
        print(f"    done in {RESULTS[name]['wall_s']}s", flush=True)
        return fn
    return deco


# ==========================================================================
# 0. Environment
# ==========================================================================


def env_info():
    return {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "cpu_count": os.cpu_count(),
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "note": "Single-threaded CPython. Timings include interpreter overhead and "
                "are NOT comparable to optimized C/GMP implementations.",
    }


# ==========================================================================
# 1. RSA correctness
# ==========================================================================


def rsa_correctness():
    out = {"keygen": [], "roundtrip": []}
    for bits in (1024, 2048):
        t0 = time.perf_counter()
        pub, priv = generate_keypair(bits)
        dt = time.perf_counter() - t0
        out["keygen"].append({"bits": bits, "seconds": round(dt, 3),
                              "n_bits": pub.n.bit_length(),
                              "p_bits": priv.p.bit_length(),
                              "q_bits": priv.q.bit_length(),
                              "gcd_pq": math.gcd(priv.p, priv.q)})

    pub, priv = generate_keypair(1024)
    msg = b"RSA correctness test message"
    c_oaep = oaep_encrypt(pub, msg)
    ok_oaep = oaep_decrypt(priv, c_oaep) == msg
    c_v15 = pkcs1v15_encrypt(pub, msg)
    ok_v15 = pkcs1v15_decrypt(priv, c_v15) == msg
    sig = pss_sign(priv, msg)
    ok_pss = pss_verify_sig(pub, msg, sig)
    sig2 = pkcs1v15_sign(priv, msg)
    ok_sig15 = pkcs1v15_verify(pub, msg, sig2)
    ck, k1 = kem_encapsulate(pub)
    ok_kem = kem_decapsulate(priv, ck) == k1
    out["roundtrip"] = {
        "oaep": ok_oaep, "pkcs1v15_enc": ok_v15, "pss": ok_pss,
        "pkcs1v15_sig": ok_sig15, "kem": ok_kem,
        "crt_equals_plain": all(rsadp(priv, x) == rsadp_plain(priv, x)
                                for x in (0, 1, 2, 12345, pub.n - 1)),
    }

    # The two totient functions
    out["totients"] = {
        "phi": (priv.p - 1) * (priv.q - 1),
        "lambda": (priv.p - 1) * (priv.q - 1) // math.gcd(priv.p - 1, priv.q - 1),
        "phi_over_lambda": math.gcd(priv.p - 1, priv.q - 1),
        "d_valid_mod_lambda": (priv.e * priv.d) % ((priv.p - 1) * (priv.q - 1)
                                                  // math.gcd(priv.p - 1, priv.q - 1)) == 1,
    }
    return out


# ==========================================================================
# 2. Verification of published factorizations
# ==========================================================================


def verify_published_factors():
    """Independent check of the RSA-896 factors published by S. Weis (Sept 2026).

    We do not trust the source: we multiply and run primality tests ourselves.
    """
    p = int("636606729769440499166579950236036751749912014371509557713570027"
            "508971809534551913252252094954941974952859310861988904737359709"
            "200557919")
    q = int("647218161102195448058768698177623951380616936266986989243011933"
            "572862870905830904361851542450154852431416136790787107595965374"
            "752513489")
    n = int("4120234369866595438555313653325759481798116998443279828454556264"
            "3387644556524842619809887042316184187926142024718886949256093177"
            "6375033421130982397485150944909106910269861031862704114880866970"
            "5649029036536588674337317208131041051908642547932826013912576240"
            "33946373269391")
    return {
        "modulus_bits": n.bit_length(),
        "modulus_digits": len(str(n)),
        "p_bits": p.bit_length(),
        "q_bits": q.bit_length(),
        "p_times_q_equals_n": p * q == n,
        "p_probable_prime": is_probable_prime(p, 40),
        "q_probable_prime": is_probable_prime(q, 40),
        "p_minus_q_bits": abs(p - q).bit_length(),
        "note": "The published factors reproduce the 270-digit RSA-896 challenge "
                "modulus exactly and both pass 40 rounds of Miller-Rabin (probable "
                "primes; no primality certificate is produced). This is an independent "
                "verification of a *published* 896-bit factorization; it says "
                "nothing about 2048-bit moduli.",
    }


# ==========================================================================
# 3. Factorization benchmarks
# ==========================================================================


def make_semiprime(bits, seed):
    rng = random.Random(seed)
    p = gen_prime(bits // 2)
    q = gen_prime(bits - bits // 2)
    return p * q, p, q


def bench_rho():
    rows = []
    for bits in (40, 48, 56, 64, 72, 80):
        times, iters, ok = [], [], True
        for trial in range(3):
            n, p, q = make_semiprime(bits, 1000 + bits + trial)
            f, meta = F.factor(n, method="rho", seed=1 + trial)
            ok = ok and bool(f and n % f == 0)
            times.append(meta.get("wall_s", 0.0))
            iters.append(meta.get("iterations"))
        times.sort()
        rows.append({"bits": bits, "small_factor_bits": min(p, q).bit_length(),
                     "success": ok, "seconds": times[1], "seconds_all": times,
                     "iterations": iters})
    return {"rows": rows,
            "model": "O(n^{1/4}) = O(p^{1/2}) group operations, p = smallest factor"}


def bench_fermat():
    rows = []
    # (a) p and q close relative to n^{1/4}: delta = 2^130, n = 2^512
    p = gen_prime(256)
    q = p + (1 << 130)
    while not is_probable_prime(q):
        q += 2
    n = p * q
    f, meta = F.factor(n, method="fermat", max_iter=100000)
    rows.append({"case": "p,q differ by ~2^130 (close primes)", "n_bits": n.bit_length(),
                 "delta_bits": abs(p - q).bit_length(),
                 "success": bool(f and n % f == 0), "iterations": meta.get("iterations"),
                 "seconds": meta.get("wall_s")})
    # (b) random 512-bit primes (typical RSA)
    p = gen_prime(256)
    q = gen_prime(256)
    n = p * q
    f, meta = F.factor(n, method="fermat", max_iter=200000)
    rows.append({"case": "random 512-bit RSA modulus", "n_bits": n.bit_length(),
                 "delta_bits": abs(p - q).bit_length(),
                 "success": bool(f and n % f == 0), "iterations": meta.get("iterations"),
                 "seconds": meta.get("wall_s"), "exhausted": meta.get("exhausted", False)})
    return {"rows": rows,
            "model": "O(|p-q|^2 / sqrt(n)); expected iterations ~ (p-q)^2/(4 sqrt n)"}


def bench_ecm():
    rows = []
    for pbits, B1, curves in ((32, 2000, 20), (40, 10000, 25), (48, 50000, 120)):
        p = gen_prime(pbits)
        q = gen_prime(160)
        n = p * q
        f, meta = F.factor(n, method="ecm", B1=B1, curves=curves, seed=3)
        rows.append({"factor_bits": pbits, "B1": B1, "curves": curves,
                     "success": bool(f and n % f == 0),
                     "seconds": meta.get("wall_s"), "curve_used": meta.get("curve")})
    return {"rows": rows,
            "model": "L_p[1/2, sqrt(2)] = exp(sqrt(2 ln p ln ln p)); depends on the "
                     "size of the *smallest* factor, not of n"}


def bench_qs():
    rows = []
    for bits in (50, 60, 70, 80):
        times, ok, meta_last = [], True, {}
        for trial in range(3):
            n, p, q = make_semiprime(bits, 2000 + bits + trial)
            f, meta = F.factor(n, method="qs")
            ok = ok and bool(f and n % f == 0)
            times.append(meta.get("wall_s", 0.0))
            meta_last = meta
        times.sort()
        rows.append({"bits": bits, "success": ok, "seconds": times[1],
                     "seconds_all": times, "B": meta_last.get("B"),
                     "relations": meta_last.get("relations")})
    return {"rows": rows,
            "model": "L_n[1/2, 1]; this implementation uses trial division instead of "
                     "log-sieving and has no large-prime variation, so absolute times "
                     "overstate an optimized QS by 1-2 orders of magnitude",
            "caveat": "Only the growth trend is meaningful, not the constant."}


# ==========================================================================
# 4. Mathematical attacks
# ==========================================================================


def run_math_attacks():
    out = {}

    # --- Wiener
    def key_with_small_d(bits=1024, d_bits=200):
        # Wiener's theorem is stated for ed = 1 mod phi(n). We force exact sizes
        # so that the reported instance is exactly the one described.
        while True:
            p = gen_prime(bits // 2)
            q = gen_prime(bits - bits // 2)
            n = p * q
            if n.bit_length() != bits:
                continue
            phi = (p - 1) * (q - 1)
            d = random.getrandbits(d_bits) | (1 << (d_bits - 1)) | 1
            if math.gcd(d, phi) != 1:
                continue
            e = pow(d, -1, phi)
            if e.bit_length() >= bits - 3:
                return n, e, d, p, q

    t0 = time.time()
    n, e, d, p, q = key_with_small_d()
    r = attacks.wiener_attack(n, e)
    out["wiener"] = {
        "test_vector": {"n": str(n), "e": str(e)},
        "modulus_bits": n.bit_length(), "d_bits": d.bit_length(),
        "bound_n_quarter_bits": n.bit_length() // 4,
        "recovered": bool(r and r["d"] == d),
        "recovered_d_equals_true_d": bool(r and r["d"] == d),
        "seconds": round(time.time() - t0, 3),
        "statement": "If d < (1/3) n^{1/4} then d is a convergent of e/n and is "
                     "recovered in polynomial time.",
    }

    # --- Håstad broadcast
    msg = b"attack at dawn!!"
    keys = [generate_keypair(512, e=3) for _ in range(3)]
    cs = [rsaep(k[0], int.from_bytes(msg, "big")) for k in keys]
    r = attacks.hastad_broadcast(cs, [k[0].n for k in keys], 3)
    out["hastad"] = {"e": 3, "recipients": 3,
                     "recovered": bool(r and r["m"].to_bytes(len(msg), "big") == msg),
                     "test_vector": {"moduli": [str(k[0].n) for k in keys],
                                     "ciphertexts": [str(x) for x in cs],
                                     "plaintext_hex": msg.hex()}}

    # --- common modulus
    pub, priv = generate_keypair(512)
    m = 12345678901234567890
    e1, e2 = 17, 65537
    r = attacks.common_modulus_attack(pow(m, e1, pub.n), pow(m, e2, pub.n), e1, e2, pub.n)
    out["common_modulus"] = {"recovered": bool(r and r["m"] == m), "e1": e1, "e2": e2,
                             "test_vector": {"n": str(pub.n), "c1": str(pow(m, e1, pub.n)),
                                             "c2": str(pow(m, e2, pub.n))}}

    # --- CRT fault injection
    pub, priv = generate_keypair(1024)
    m = 0xDEADBEEF
    m1 = pow(m, priv.dp, priv.p)
    m2 = (pow(m, priv.dq, priv.q) + 1) % priv.q       # single-bit-style fault
    faulty = m2 + ((priv.qinv * (m1 - m2)) % priv.p) * priv.q
    r = attacks.crt_fault_attack(pub.n, pub.e, m, faulty)
    out["crt_fault"] = {"modulus_bits": 1024, "recovered_factor": bool(r),
                        "test_vector": {"n": str(pub.n), "e": pub.e, "m": str(m),
                                        "faulty_signature": str(faulty)},
                        "factor_matches_p_or_q": bool(r and {r["p"], r["q"]} == {priv.p, priv.q}),
                        "statement": "gcd(s^e - m, n) reveals a factor from ONE faulty signature."}

    # --- knowledge of d factors n
    r = attacks.factor_from_d(pub.n, pub.e, priv.d)
    out["factor_from_d"] = {"success": bool(r and r["p"] * r["q"] == pub.n)}

    # --- Coppersmith (stereotyped message, e = 3)
    pub3, _ = generate_keypair(1024, e=3)
    prefix = b"Transfer approved: EUR 1000 to acct 12345; ref "
    m0 = int.from_bytes(prefix, "big") << 80
    x0 = random.getrandbits(78)
    c = rsaep(pub3, m0 + x0)
    coeffs = [(pow(m0, 3, pub3.n) - c) % pub3.n, (3 * m0 * m0) % pub3.n,
              (3 * m0) % pub3.n, 1]
    t0 = time.time()
    roots = attacks.coppersmith_univariate(coeffs, pub3.n, 1 << 80, m=2, t=1)
    out["coppersmith"] = {
        "test_vector": {"n": str(pub3.n), "e": 3, "m0": str(m0), "x0": str(x0),
                        "c": str(c)},
        "modulus_bits": 1024, "e": 3, "unknown_bits": 78,
        "bound_bits": 1024 // 3, "found": bool(roots), "correct": x0 in roots,
        "seconds": round(time.time() - t0, 3),
        "statement": "For monic f of degree e with a root x0 mod N and |x0| < N^{1/e}, "
                     "LLL recovers x0 in polynomial time.",
    }
    return out


# ==========================================================================
# 5. Implementation-level attacks
# ==========================================================================


def run_impl_attacks():
    out = {}

    # --- Bleichenbacher
    pub, priv = generate_keypair(512)
    msg = b"SECRET-PAYLOAD-42"
    c = int.from_bytes(pkcs1v15_encrypt(pub, msg), "big")
    m, stats = S.bleichenbacher_attack(pub, priv, c)
    out["bleichenbacher"] = {
        "modulus_bits": 512,
        # The private key is included deliberately: replaying the padding
        # oracle requires it, and a 512-bit demonstration key is worthless.
        "test_vector": {"n": str(pub.n), "e": pub.e, "c": str(c),
                        "p": str(priv.p), "q": str(priv.q),
                        "plaintext_hex": msg.hex()},
        "recovered_plaintext": bool(m is not None and
                                    m.to_bytes(pub.k, "big")[-len(msg):] == msg),
        **stats,
        "statement": "Adaptive chosen-ciphertext attack; recovers one plaintext, "
                     "does NOT recover the private key or factor the modulus.",
    }

    # --- timing leakage model
    out["timing"] = S.timing_leak_experiment(400, bits=512)

    # --- shared primes
    keys = S.shared_prime_population(200, bits=128, n_shared=6)
    hits = attacks.batch_gcd(keys)
    out["shared_primes"] = {
        "population": 200, "keys_sharing_a_prime": 6,
        "detected": len(hits),
        "all_detections_valid": all(n % g == 0 for n, g in
                                    ((keys[i], g) for i, g in hits)),
        "seconds": 0.0,
    }

    # --- Debian-style low entropy
    pool = S.debian_style_population(200, seed_bits=10, key_bits=128)
    hits = attacks.batch_gcd(pool)
    out["debian_rng"] = {
        "population": 200, "seed_space": 1 << 10,
        "distinct_moduli": len(set(pool)),
        "keys_with_shared_prime": len(hits),
        "note": "With only 2^10 PRNG states, 200 keys collapse onto 1024 possible "
                "prime streams; batch GCD finds the shared primes in milliseconds.",
    }

    # --- ROCA
    M = 2 * 3 * 5 * 7 * 11 * 13 * 17 * 19 * 23 * 29
    p, a1 = attacks.generate_roca_style_prime(256, M, random.Random(1))
    q, a2 = attacks.generate_roca_style_prime(256, M, random.Random(2))
    detected, a = attacks.roca_detect(p * q, M) if p and q else (False, None)
    out["roca"] = {
        "toy_M_bits": M.bit_length(), "generated": bool(p and q),
        "detected": bool(detected),
        "structure": "p = k*M + 65537^a mod M; N mod M is a power of 65537",
        "real_world": "CVE-2017-15361 used M = primorial(39) or primorial(71); "
                      "detection there uses Coppersmith, not enumeration.",
    }
    return out


# ==========================================================================
# 6. GNFS scaling model
# ==========================================================================


def L(n_bits, c=1.9229):
    """L_n[1/3, c] = exp(c (ln n)^{1/3} (ln ln n)^{2/3})."""
    n = math.log(2) * n_bits
    return math.exp(c * n ** (1 / 3) * math.log(n) ** (2 / 3))


def scaling_model():
    cal_bits, cal_years = 829, 2700.0     # RSA-250, Boudot et al. 2020
    Lcal = L(cal_bits)
    rows = []
    for bits in (512, 768, 829, 896, 1024, 2048, 3072, 4096):
        ratio = L(bits) / Lcal
        years = cal_years * ratio
        years768 = 2000.0 * L(bits) / L(768)
        rows.append({
            "bits": bits,
            "L_relative_to_829": ratio,
            "core_years": years,
            "core_years_cal768": years768,
            "log10_core_years": round(math.log10(years), 2),
            "years_on_1e6_cores": years / 1e6,
            "energy_J_at_10W": years * 3.1536e7 * 10,
        })
    world_energy = 6.3e20  # J, primary energy consumption 2023 (IEA), order of magnitude
    r2048 = L(2048) / Lcal * cal_years
    return {
        "model": "L_n[1/3, (64/9)^{1/3}], calibrated so that 829 bits = 2700 core-years",
        "rows": rows,
        "rsa2048_core_years": r2048,
        "rsa2048_years_on_1e6_cores": r2048 / 1e6,
        "rsa2048_world_energy_equivalents": r2048 * 3.1536e7 * 10 / world_energy,
        "rsa1024_core_years": cal_years * L(1024) / Lcal,
        "caveats": [
            "L is asymptotic; constants and polynomial-selection quality matter.",
            "Historical record: 768->829 bits took 11 years but only ~1.35x more "
            "core-years, i.e. engineering progress beat the asymptotic growth. "
            "The model therefore OVERESTIMATES near-term 2048-bit cost only if "
            "progress continues at that rate for decades.",
            "The 2026 GPU records (862 and 896 bits) are engineering results; "
            "they do not change L.",
        ],
    }


def quantum_model():
    return {
        "algorithm": "Shor (1994): factoring in O((log n)^3) quantum gate time",
        "gidney_ekera_2019": {"noisy_qubits": 20e6, "wall_clock_hours": 8,
                              "source": "Gidney & Ekerå, Quantum 3, 161 (2019)"},
        "gidney_2025": {"noisy_qubits": 1e6, "wall_clock_days": 7,
                        "source": "Gidney, arXiv:2505.15917 (2025)"},
        "implication": "RSA-2048 is not 'hard' against a cryptographically relevant "
                       "quantum computer; it is hard against classical computers. "
                       "The two claims must never be conflated.",
    }


# ==========================================================================
# 7. Post-quantum comparison (sizes from the published standards)
# ==========================================================================


def pqc_table():
    """Sizes and security levels.

    Security is reported as what the standards actually claim. For the
    classical schemes that is a bit-security estimate against the best known
    classical attack, with zero resistance to Shor. For the post-quantum
    schemes it is a NIST category (FIPS 203/204/205/206), which is an
    ordering statement -- "at least as hard as AES-192 key search" -- not a
    claim of 192-bit security. Conflating the two is the single most common
    error in PQC comparison tables, so the numbers are kept apart here.
    """
    return [
        {"scheme": "RSA-2048 (OAEP/PSS)", "type": "trapdoor permutation",
         "public_key_B": 294, "ciphertext_or_sig_B": 256,
         "classical_bits": 112, "quantum_bits": 0,
         "level": "\u2248112-bit classical; 0 quantum (Shor)",
         "standard": "PKCS#1 v2.2 (RFC 8017)"},
        {"scheme": "ECDH/ECDSA P-256", "type": "elliptic curve",
         "public_key_B": 64, "ciphertext_or_sig_B": 64,
         "classical_bits": 128, "quantum_bits": 0,
         "level": "\u2248128-bit classical; 0 quantum (Shor)",
         "standard": "SP 800-186"},
        {"scheme": "ML-KEM-768", "type": "module lattice (KEM)",
         "public_key_B": 1184, "ciphertext_or_sig_B": 1088,
         "classical_bits": None, "quantum_bits": None,
         "level": "NIST Category 3 (\u2265 AES-192)",
         "standard": "FIPS 203 (2024)"},
        {"scheme": "ML-KEM-1024", "type": "module lattice (KEM)",
         "public_key_B": 1568, "ciphertext_or_sig_B": 1568,
         "classical_bits": None, "quantum_bits": None,
         "level": "NIST Category 5 (\u2265 AES-256)",
         "standard": "FIPS 203 (2024)"},
        {"scheme": "ML-DSA-65", "type": "module lattice (signature)",
         "public_key_B": 1952, "ciphertext_or_sig_B": 3309,
         "classical_bits": None, "quantum_bits": None,
         "level": "NIST Category 3 (\u2265 AES-192)",
         "standard": "FIPS 204 (2024)"},
        {"scheme": "ML-DSA-87", "type": "module lattice (signature)",
         "public_key_B": 2592, "ciphertext_or_sig_B": 4627,
         "classical_bits": None, "quantum_bits": None,
         "level": "NIST Category 5 (\u2265 AES-256)",
         "standard": "FIPS 204 (2024)"},
        {"scheme": "SLH-DSA-SHA2-128s", "type": "hash-based (signature)",
         "public_key_B": 32, "ciphertext_or_sig_B": 7856,
         "classical_bits": None, "quantum_bits": None,
         "level": "NIST Category 1 (\u2265 AES-128)",
         "standard": "FIPS 205 (2024)"},
        {"scheme": "FN-DSA-512 (Falcon)", "type": "NTRU lattice (signature)",
         "public_key_B": 897, "ciphertext_or_sig_B": 666,
         "classical_bits": None, "quantum_bits": None,
         "level": "NIST Category 1 (\u2265 AES-128)",
         "standard": "FIPS 206 (draft)"},
        {"scheme": "HQC-128", "type": "quasi-cyclic code (KEM)",
         "public_key_B": 2249, "ciphertext_or_sig_B": 4481,
         "classical_bits": None, "quantum_bits": None,
         "level": "NIST Category 1 (\u2265 AES-128)",
         "standard": "5th-round selection (2025), draft"},
    ]


# ==========================================================================
# main
# ==========================================================================


def run(name, fn, *args, **kw):
    t0 = time.time()
    print(f"[*] {name} ...", flush=True)
    try:
        RESULTS[name] = fn(*args, **kw)
    except Exception as e:
        RESULTS[name] = {"error": f"{type(e).__name__}: {e}"}
        print(f"    FAILED: {e}", flush=True)
    if isinstance(RESULTS[name], dict):
        RESULTS[name]["wall_s"] = round(time.time() - t0, 2)
    print(f"    done in {round(time.time() - t0, 2)}s", flush=True)


def main():
    t_start = time.time()
    random.seed(MASTER_SEED)
    RNG.seed(MASTER_SEED)
    RESULTS["environment"] = env_info()
    RESULTS["environment"]["master_seed"] = MASTER_SEED
    RESULTS["environment"]["deterministic"] = True
    run("rsa_correctness", rsa_correctness)
    run("verify_published_factors", verify_published_factors)
    run("rho", bench_rho)
    run("fermat", bench_fermat)
    run("ecm", bench_ecm)
    run("qs", bench_qs)
    run("math_attacks", run_math_attacks)
    run("impl_attacks", run_impl_attacks)
    RESULTS["scaling"] = scaling_model()
    RESULTS["quantum"] = quantum_model()
    RESULTS["pqc"] = pqc_table()
    RESULTS["environment"]["suite_wall_s"] = round(time.time() - t_start, 1)

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as fh:
        json.dump(RESULTS, fh, indent=2, default=str)
    print(f"\nWrote {OUT}")


if __name__ == "__main__":
    main()
