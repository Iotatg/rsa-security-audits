"""
experiments.py -- four reproducible audits of the heuristics behind RSA security.

E1  Dickman/smoothness audit: exact Psi(x,y) vs x*rho(u)
E2  Fermat step count: exact formula vs measured iterations
E3  LLL root-Hermite factor: typical behaviour vs worst-case bound
E4  Coppersmith success boundary: measured vs the lattice-determinant prediction
E5  Batch-GCD collision rate vs the birthday bound

Every number in the accompanying report comes from this file.
Run: python3 experiments.py
"""

from __future__ import annotations

import json
import math
import os
import random
import statistics
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "results", "results.json")
R = {}


# ==========================================================================
# utilities
# ==========================================================================


def primes_upto(n: int) -> np.ndarray:
    sieve = np.ones(n + 1, dtype=bool)
    sieve[:2] = False
    for i in range(2, int(n ** 0.5) + 1):
        if sieve[i]:
            sieve[i * i::i] = False
    return np.nonzero(sieve)[0]


def lpf_array(n: int) -> np.ndarray:
    """lpf[k] = largest prime factor of k (0 for k<2)."""
    lpf = np.zeros(n + 1, dtype=np.uint32)
    for p in primes_upto(n):
        lpf[p::p] = p
    return lpf


def is_prime(n: int) -> bool:
    if n < 2:
        return False
    for p in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
        if n % p == 0:
            return n == p
    d, s = n - 1, 0
    while d % 2 == 0:
        d //= 2
        s += 1
    for a in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
        x = pow(a, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(s - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False
    return True


def gen_prime(bits: int, rng: random.Random) -> int:
    while True:
        p = rng.getrandbits(bits) | (1 << (bits - 1)) | 1
        if is_prime(p):
            return p


# ==========================================================================
# Dickman function rho(u)
# ==========================================================================


def dickman_grid(u_max: float = 12.0, h: float = 1e-4):
    """Second-order integration of u*rho'(u) = -rho(u-1), rho(u)=1 on [0,1].

    Uses the trapezoid rule with the shifted value already known:
        rho(u+h) = rho(u) - h/2 * [ rho(u-1)/u + rho(u+h-1)/(u+h) ]
    """
    n = int(round(u_max / h))
    rho = np.zeros(n + 1)
    rho[: int(round(1 / h)) + 1] = 1.0
    i1 = int(round(1 / h))
    for i in range(i1, n):
        u = i * h
        rho[i + 1] = rho[i] - 0.5 * h * (rho[i - i1] / u + rho[i + 1 - i1] / (u + h))
    return rho


def rho_eval(grid, u: float, h: float = 1e-4) -> float:
    x = u / h
    i = int(x)
    if i >= len(grid) - 1:
        return grid[-1]
    f = x - i
    return (1 - f) * grid[i] + f * grid[i + 1]


# ==========================================================================
# E1 -- smoothness audit
# ==========================================================================


def e1_smoothness():
    xs = [10 ** 5, 10 ** 6, 10 ** 7, 10 ** 8]
    us = [2, 3, 4, 5, 6, 7, 8]
    grid = dickman_grid()
    lpf = lpf_array(max(xs))
    rows = []
    for x in xs:
        for u in us:
            y = int(round(x ** (1.0 / u)))
            if y < 2:
                continue
            count = int(np.count_nonzero(lpf[2:x + 1] <= y)) + 1  # +1 for the number 1
            pred = x * rho_eval(grid, u)
            in_range = u <= math.log(x) / math.log(math.log(x))
            rows.append({"x": x, "u": u, "y": y, "psi": count,
                         "x_rho": pred, "ratio": count / pred,
                         "in_de_bruijn_range": bool(in_range)})
    return {"rows": rows,
            "rho_check_2": {"computed": rho_eval(grid, 2.0), "exact": 1 - math.log(2)},
            "rho_check_3": rho_eval(grid, 3.0),
            "rho_check_4": rho_eval(grid, 4.0)}



# --------------------------------------------------------------------------
# E1b -- smoothness probability in the sieving regime (Monte Carlo, exact)
# --------------------------------------------------------------------------


def _tonelli(n, p):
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
                raise ValueError
        b = pow(c, 1 << (m - i - 1), p)
        m, c = i, b * b % p
        t, r = t * c % p, r * b % p
    return r


def smooth_rate(n_bits: int, B: int, samples: int = 400000, seed: int = 5):
    """Measure the B-smoothness density of Q(x) = (x0+i)^2 - n.

    Compares with the heuristic prediction sum_i rho(u_i), where
    u_i = ln Q(x0+i) / ln B -- the correct object, not rho evaluated at a
    single representative size.
    """
    rng = random.Random(seed)
    p0 = gen_prime(n_bits // 2, rng)
    q0 = gen_prime(n_bits - n_bits // 2, rng)
    n = p0 * q0
    x0 = math.isqrt(n) + 1
    vals = [(x0 + i) * (x0 + i) - n for i in range(samples)]

    primes = []
    for pp in primes_upto(B):
        p = int(pp)
        if p == 2 or pow(n % p, (p - 1) // 2, p) in (1, 0):
            primes.append(p)

    for p in primes:
        if p == 2:
            roots = [n & 1]
        else:
            r = _tonelli(n % p, p)
            roots = [r, (p - r) % p]
        for r in roots:
            start = (r - x0) % p
            for idx in range(start, samples, p):
                v = vals[idx]
                while v % p == 0:
                    v //= p
                vals[idx] = v

    smooth = sum(1 for v in vals if v == 1)
    grid = dickman_grid()
    lnB = math.log(B)
    expected = 0.0
    for i in range(0, samples, 7):          # subsample for the rho sum
        q = (x0 + i) * (x0 + i) - n
        expected += rho_eval(grid, math.log(q) / lnB)
    expected *= samples / len(range(0, samples, 7))
    rate = smooth / samples
    pred = expected / samples
    sigma = math.sqrt(smooth) / samples
    return {"n_bits": n_bits, "B": B, "samples": samples,
            "smooth": smooth, "rate": rate,
            "u_median": math.log((x0 + samples // 2) ** 2 - n) / lnB,
            "predicted_rate": pred,
            "ratio": rate / pred if pred else None,
            "poisson_rel_error": (sigma / rate) if rate else None,
            "block_value_bits": ((x0 + samples // 2) ** 2 - n).bit_length()}


def e1b_sieving():
    rows = []
    for n_bits, B in ((72, 240000), (72, 40000), (72, 11000),
                      (72, 3500), (72, 1500)):
        rows.append(smooth_rate(n_bits, B))
    return {"rows": rows}



def _is_smooth(v, primes, B):
    for p in primes:
        if p * p > v:
            break
        while v % p == 0:
            v //= p
    return v == 1 or v <= B


def e1c_control(n_bits=72, configs=((11000, 20000), (3500, 20000)), seed=3):
    """Matched control: random odd integers with the same bit-length distribution
    as the polynomial values, same smoothness bound."""
    out = []
    for B, samples in configs:
        rng = random.Random(seed)
        p0 = gen_prime(n_bits // 2, rng)
        q0 = gen_prime(n_bits - n_bits // 2, rng)
        n = p0 * q0
        x0 = math.isqrt(n) + 1
        primes = [int(p) for p in primes_upto(B)]
        grid = dickman_grid()
        lnB = math.log(B)
        cnt = 0
        exp = 0.0
        for i in range(samples):
            b = ((x0 + i) ** 2 - n).bit_length()
            v = rng.getrandbits(b) | (1 << (b - 1)) | 1
            exp += rho_eval(grid, math.log(v) / lnB)
            if _is_smooth(v, primes, B):
                cnt += 1
        rate = cnt / samples
        pred = exp / samples
        out.append({"B": B, "samples": samples, "rate": rate,
                    "predicted_rate": pred, "ratio": rate / pred,
                    "poisson_rel_error": math.sqrt(cnt) / cnt if cnt else None})
    return {"rows": out}


# ==========================================================================
# E2 -- Fermat
# ==========================================================================


def fermat_steps(n: int, p: int, q: int, limit: int = 10 ** 7):
    a = math.isqrt(n)
    if a * a < n:
        a += 1
    steps = 0
    while steps <= limit:
        b2 = a * a - n
        b = math.isqrt(b2)
        if b * b == b2:
            return steps, a
        a += 1
        steps += 1
    return None, None


def e2_fermat():
    rng = random.Random(20261201)
    rows, mismatches = [], []
    ratios = []
    for trial in range(500):
        bits = rng.choice([8, 10, 12, 14, 16])
        p = gen_prime(bits, rng)
        q = gen_prime(bits, rng)
        if p == q:
            continue
        n = p * q
        if p > q:
            p, q = q, p
        steps, a = fermat_steps(n, p, q)
        predicted = (p + q) // 2 - math.ceil(math.sqrt(n))
        if steps != predicted:
            mismatches.append({"n": n, "steps": steps, "predicted": predicted})
        delta = q - p
        approx = delta * delta / (8 * math.sqrt(n))
        if approx > 0:
            ratios.append(steps / approx)
        rows.append({"bits": bits, "steps": steps, "predicted": predicted,
                     "delta_bits": delta.bit_length(),
                     "ratio_to_delta_sq": steps / approx if approx else None})
    return {
        "trials": len(rows),
        "mismatches": len(mismatches),
        "mismatch_examples": mismatches[:5],
        "max_abs_error": max(abs(r["steps"] - r["predicted"]) for r in rows),
        "ratio_median": statistics.median([r for r in ratios if r > 0]),
        "ratio_min": min([r for r in ratios if r > 0]),
        "ratio_max": max([r for r in ratios if r > 0]),
        "identity_max_rel_error": max(
            abs(((p + q) / 2 - math.sqrt(p * q)) - (math.sqrt(q) - math.sqrt(p)) ** 2 / 2)
            / max(1.0, (p + q) / 2)
            for p, q in [(gen_prime(40, random.Random(i)), gen_prime(40, random.Random(i + 1)))
                         for i in range(50)] if p != q),
    }


# ==========================================================================
# E2b -- the Fermat expectation constant (Proposition 3)
# ==========================================================================
#
# Model: p = A(1+U), q = A(1+V), A = 2^(b-1), U,V ~ U[0,1].
# With s = sqrt(1+U), t = sqrt(1+V):
#     k*/sqrt(n) = (t-s)^2/(2st) = (1/2)(t/s + s/t - 2)
# so E[k*/sqrt(n)] = E[s]E[1/s] - 1, both integrals elementary.
# The first draft averaged numerator and denominator separately and got
# sqrt(n)/192; that is E[num]/E[den], not E[num/den].


def e2b_fermat_constant():
    Es = (2.0 / 3.0) * (2 ** 1.5 - 1)          # E[s],   density 2s on [1, sqrt2]
    Einv = 2 * (math.sqrt(2) - 1)              # E[1/s]
    val = Es * Einv - 1                        # E[k*/sqrt n]
    C = 1.0 / val                              # the constant

    # Monte Carlo on the model itself.
    rng = random.Random(20261202)
    N = 400_000
    acc = []
    for _ in range(N):
        s = math.sqrt(1 + rng.random())
        t = math.sqrt(1 + rng.random())
        acc.append((t - s) ** 2 / (2 * s * t))
    mc = statistics.mean(acc)
    mc_se = statistics.pstdev(acc) / math.sqrt(N)

    # Same quantity with real primes drawn uniformly from [2^(b-1), 2^b).
    by_b = {}
    for b in (20, 24, 28, 32):
        prng = random.Random(1000 + b)
        n_trials = 20_000
        vals = []
        for _ in range(n_trials):
            p = gen_prime(b, prng)
            q = gen_prime(b, prng)
            if p == q:
                continue
            if p > q:
                p, q = q, p
            n = p * q
            a0 = math.isqrt(n)
            if a0 * a0 < n:
                a0 += 1
            vals.append(((p + q) // 2 - a0) / math.sqrt(n))
        m = statistics.mean(vals)
        se = statistics.pstdev(vals) / math.sqrt(len(vals))
        by_b[b] = {"mean": m, "se": se, "reciprocal": 1 / m,
                   "reciprocal_se": se / (m * m), "samples": len(vals)}

    # Effect of the prime density 1/ln x instead of a flat U.
    skew = {}
    for b in (20, 32):
        lnA = (b - 1) * math.log(2)
        grid = np.linspace(0.0, 1.0, 200_001)
        w = 1.0 / (lnA + np.log(1 + grid))
        cdf = np.cumsum(w)
        cdf = (cdf - cdf[0]) / (cdf[-1] - cdf[0])
        srng = random.Random(555)
        vals = []
        for _ in range(60_000):
            s = math.sqrt(1 + float(np.interp(srng.random(), cdf, grid)))
            t = math.sqrt(1 + float(np.interp(srng.random(), cdf, grid)))
            vals.append((t - s) ** 2 / (2 * s * t))
        skew[b] = {"mean": statistics.mean(vals),
                   "reciprocal": 1 / statistics.mean(vals)}

    return {
        "E_s": Es, "E_inv_s": Einv,
        "value": val, "constant": C,
        "closed_form_value": (17 - 12 * math.sqrt(2)) / 3,
        "closed_form_constant": 51 + 36 * math.sqrt(2),
        "naive_constant": 192,
        "ratio_naive_to_correct": 192 / C,
        "mc_model": mc, "mc_model_se": mc_se, "mc_model_n": N,
        "mc_model_reciprocal": 1 / mc, "mc_model_reciprocal_se": mc_se / (mc * mc),
        "primes_by_b": by_b,
        "skew_model": skew,
    }


# ==========================================================================
# E3 -- LLL root-Hermite factor
# ==========================================================================


def e3_lll():
    from fpylll import IntegerMatrix, LLL
    rng = random.Random(7)
    out = []
    for n in (10, 15, 20, 25, 30, 40, 50):
        deltas = []
        for _ in range(80):
            B = IntegerMatrix(n, n)
            for i in range(n):
                for j in range(n):
                    B[i, j] = rng.randrange(-1000, 1001)
            try:
                LLL.reduction(B)
            except Exception:
                continue
            b1 = math.sqrt(sum(int(B[0, j]) ** 2 for j in range(n)))
            M = np.array([[int(B[i, j]) for j in range(n)] for i in range(n)], dtype=float)
            sign, logdet = np.linalg.slogdet(M)
            if logdet == -math.inf or b1 == 0:
                continue
            det = math.exp(logdet)
            if det <= 0:
                continue
            delta = (b1 / det ** (1.0 / n)) ** (1.0 / n)
            deltas.append(delta)
        deltas.sort()
        out.append({"n": n, "samples": len(deltas),
                    "median": statistics.median(deltas),
                    "q25": deltas[len(deltas) // 4],
                    "q75": deltas[3 * len(deltas) // 4],
                    "max": deltas[-1],
                    "worst_case": 2 ** 0.25})
    return {"rows": out, "worst_case_bound": 2 ** 0.25}


# ==========================================================================
# E4 -- Coppersmith boundary
# ==========================================================================


def _coppersmith(coeffs, N, X, m, t):
    """Return True iff a small root is found (monic cubic, e=3)."""
    import sympy
    from fpylll import IntegerMatrix, LLL

    x = sympy.Symbol("x")
    f = sum(c * x ** i for i, c in enumerate(coeffs))
    polys = []
    for i in range(m):
        for j in range(3):
            polys.append(sympy.expand(x ** j * N ** (m - i) * f ** i))
    for j in range(t):
        polys.append(sympy.expand(x ** j * f ** m))
    dim = len(polys)
    deg = max(sympy.degree(pp) for pp in polys)
    B = IntegerMatrix(dim, deg + 1)
    for row, pp in enumerate(polys):
        pc = sympy.Poly(pp, x)
        for k in range(pc.degree() + 1):
            B[row, k] = int(pc.coeff_monomial(x ** k)) * X ** k
    LLL.reduction(B)
    for row in range(min(3, dim)):
        cs = [int(B[row, k]) // X ** k for k in range(deg + 1)]
        while len(cs) > 1 and cs[-1] == 0:
            cs.pop()
        if len(cs) < 2:
            continue
        try:
            poly = sympy.Poly(sum(c * x ** i for i, c in enumerate(cs)), x)
            for r, _ in poly.ground_roots().items():
                r = int(r)
                if abs(r) <= X and sum(c * pow(r, i, N) for i, c in enumerate(coeffs)) % N == 0:
                    return True
        except Exception:
            continue
    return False


def coppersmith_threshold_bits(bits, m, t, delta=3):
    """The X-exponent implied by the determinant + LLL + HGG conditions."""
    w = delta * m + t
    exp_N = m - delta * m * (m + 1) / (2 * w)
    Xexp = exp_N * 2.0 / (w - 1)
    # constant: X < N^Xexp * (2^{-(w-1)/4} / sqrt(w))^{2/(w-1)}
    const = (2 ** (-(w - 1) / 4) / math.sqrt(w)) ** (2.0 / (w - 1))
    return Xexp * bits + math.log2(const)


def e4_coppersmith():
    rng = random.Random(99)
    configs = [(2, 1), (3, 2), (4, 2)]
    out = []
    for (m, t) in configs:
        pred = coppersmith_threshold_bits(512, m, t)
        rows = []
        for offset in (-8, -5, -2, 0, 2, 5):
            b = int(round(pred)) + offset
            successes = 0
            trials = 5
            for _ in range(trials):
                # e = 3 key
                while True:
                    p = gen_prime(256, rng)
                    q = gen_prime(256, rng)
                    if p != q and (p - 1) % 3 and (q - 1) % 3 and (p * q).bit_length() == 512:
                        break
                N = p * q
                m0 = rng.getrandbits(200) << b
                x0 = rng.getrandbits(b)
                c = pow(m0 + x0, 3, N)
                coeffs = [(pow(m0, 3, N) - c) % N, (3 * m0 * m0) % N, (3 * m0) % N, 1]
                if _coppersmith(coeffs, N, 1 << b, m, t):
                    successes += 1
            rows.append({"x_bits": b, "success_rate": successes / trials})
        out.append({"m": m, "t": t, "predicted_bits": pred, "rows": rows})
    return {"configs": out}


# ==========================================================================
# E5 -- batch GCD birthday
# ==========================================================================


def e5_batchgcd():
    rng = random.Random(4242)
    out = []
    for s in (500, 2000):
        pool = [gen_prime(40, rng) for _ in range(s)]
        for k in (20, 40, 80):
            hits = 0
            trials = 50
            for _ in range(trials):
                chosen = [rng.randrange(s) for _ in range(k)]
                if len(set(chosen)) < k:
                    hits += 1
            pred = 1 - math.exp(-k * (k - 1) / (2 * s))
            out.append({"pool": s, "keys": k, "observed": hits / trials,
                        "predicted": pred})
    return {"rows": out}


# ==========================================================================
# main
# ==========================================================================


def main():
    t0 = time.time()
    for name, fn in (("e1_smoothness", e1_smoothness),
                     ("e1b_sieving", e1b_sieving),
                     ("e1c_control", e1c_control),
                     ("e2_fermat", e2_fermat),
                     ("e2b_fermat_constant", e2b_fermat_constant),
                     ("e3_lll", e3_lll),
                     ("e4_coppersmith", e4_coppersmith),
                     ("e5_batchgcd", e5_batchgcd)):
        t = time.time()
        print(f"[*] {name}", flush=True)
        R[name] = fn()
        R[name]["wall_s"] = round(time.time() - t, 2)
        print(f"    {R[name]['wall_s']}s", flush=True)
    R["environment"] = {"python": sys.version.split()[0], "numpy": np.__version__,
                        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    R["total_wall_s"] = round(time.time() - t0, 1)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(R, open(OUT, "w"), indent=2, default=str)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
