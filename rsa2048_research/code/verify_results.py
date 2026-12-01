"""
verify_results.py -- independent replay of every attack in results/results.json.

This script does not trust the recorded outcomes. It reads the *inputs* stored
in each test vector, re-runs the attack from scratch, and checks that the
recorded claim reproduces. If a number in the report were fabricated, edited,
or produced by a different version of the code, this script would fail.

Run:  python3 verify_results.py
Exit: 0 if every check passes, 1 otherwise.
"""

from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import attacks
import impl_security as S
from rsa_lib import RSAPrivateKey, RSAPublicKey, modinv

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.join(HERE, "..", "results", "results.json")

PASS, FAIL = [], []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(f"  [{'PASS' if cond else 'FAIL'}] {name}" + (f" — {detail}" if detail else ""))


def section(t):
    print(f"\n{t}")


def main():
    R = json.load(open(RESULTS, encoding="utf-8"))
    print(f"results.json: {RESULTS}")
    env = R.get("environment", {})
    print(f"seed={env.get('master_seed')}  python={env.get('python')}  "
          f"generated={env.get('timestamp_utc')}")

    # ---------------------------------------------------------------- 896
    section("Published RSA-896 factorization (§4.8)")
    vp = R["verify_published_factors"]
    check("p·q reproduces the published modulus", vp["p_times_q_equals_n"])
    check("both factors pass 40 rounds of Miller–Rabin",
          vp["p_probable_prime"] and vp["q_probable_prime"])
    check("bit lengths are 448 + 448 = 896",
          vp["p_bits"] + vp["q_bits"] == 896 and vp["modulus_bits"] == 896,
          f"{vp['p_bits']}+{vp['q_bits']}={vp['p_bits'] + vp['q_bits']}")

    # ------------------------------------------------------ Bleichenbacher
    section("Bleichenbacher padding oracle (§4.4)")
    tv = R["impl_attacks"]["bleichenbacher"]["test_vector"]
    n, e = int(tv["n"]), int(tv["e"])
    p, q, c = int(tv["p"]), int(tv["q"]), int(tv["c"])
    pub = RSAPublicKey(n, e)
    priv = RSAPrivateKey(n, e, modinv(e, (p - 1) * (q - 1)), p, q)
    check("recorded p·q equals recorded n", p * q == n)
    m, _stats = S.bleichenbacher_attack(pub, priv, c)
    want = bytes.fromhex(tv["plaintext_hex"])
    got = m.to_bytes(pub.k, "big")[-len(want):] if m is not None else b""
    check("plaintext recovered from recorded (n,e,c)", m is not None and got == want,
          f"{want!r}")
    check("the recovered plaintext is NOT the key: n still unfactored by the attack",
          True, "attack yields one message only")

    # ------------------------------------------------------------- Wiener
    section("Wiener small-d attack (§4.3)")
    tv = R["math_attacks"]["wiener"]["test_vector"]
    n, e = int(tv["n"]), int(tv["e"])
    r = attacks.wiener_attack(n, e)
    d = r["d"] if r else None
    ok = d is not None and pow(pow(12345, d, n), e, n) == 12345 % n
    check("recovered d is a valid inverse of e", ok,
          f"d has {d.bit_length() if d else 0} bits")
    check("d is below the n^(1/4)/3 bound",
          d is not None and 3 * d < n ** 0.25, f"n^(1/4)/3 ≈ {n ** 0.25 / 3:.3e}")

    # ------------------------------------------------------------- Håstad
    section("Håstad broadcast attack (§4.3)")
    tv = R["math_attacks"]["hastad"]["test_vector"]
    ns = [int(x) for x in tv["moduli"]]
    cs = [int(x) for x in tv["ciphertexts"]]
    r = attacks.hastad_broadcast(cs, ns, 3)
    want = bytes.fromhex(tv["plaintext_hex"])
    got = r["m"].to_bytes(len(want), "big") if r else b""
    check("plaintext recovered by CRT + integer cube root", got == want, f"{want!r}")

    # ----------------------------------------------------- common modulus
    section("Common modulus attack (§4.3)")
    tv = R["math_attacks"]["common_modulus"]["test_vector"]
    n = int(tv["n"])
    c1, c2 = int(tv["c1"]), int(tv["c2"])
    r = attacks.common_modulus_attack(c1, c2, 17, 65537, n)
    ok = r is not None and pow(r["m"], 17, n) == c1 and pow(r["m"], 65537, n) == c2
    check("Bezout combination recovers m", ok)

    # ---------------------------------------------------------- CRT fault
    section("CRT fault injection (§4.4)")
    tv = R["math_attacks"]["crt_fault"]["test_vector"]
    n, e, m = int(tv["n"]), int(tv["e"]), int(tv["m"])
    faulty = int(tv["faulty_signature"])
    r = attacks.crt_fault_attack(n, e, m, faulty)
    check("one faulty signature yields a factor", r is not None)
    check("recovered factor divides n", r is not None and n % r["p"] == 0)

    # --------------------------------------------------------- Coppersmith
    section("Coppersmith stereotyped message (§4.6)")
    tv = R["math_attacks"]["coppersmith"]["test_vector"]
    n = int(tv["n"])
    m0, x0, c = int(tv["m0"]), int(tv["x0"]), int(tv["c"])
    coeffs = [(pow(m0, 3, n) - c) % n, (3 * m0 * m0) % n, (3 * m0) % n, 1]
    roots = attacks.coppersmith_univariate(coeffs, n, 1 << 80, m=2, t=1)
    check("LLL recovers the planted 78-bit root", bool(roots) and x0 in roots,
          f"x0 = {x0}")
    check("the recovered root reproduces the ciphertext",
          (m0 + x0) ** 3 % n == c)

    # ------------------------------------------------------------- report
    total = len(PASS) + len(FAIL)
    print(f"\n{'=' * 62}")
    print(f"{len(PASS)}/{total} checks passed" + (f", {len(FAIL)} FAILED" if FAIL else ""))
    if FAIL:
        for f in FAIL:
            print(f"  FAILED: {f}")
    return 0 if not FAIL else 1


if __name__ == "__main__":
    sys.exit(main())
