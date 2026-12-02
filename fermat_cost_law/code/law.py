"""The Fermat cost law -- experiments.

Five measurements, all seeded:

  E1  k* = floor((sqrt q - sqrt p)^2 / 2) = floor((q-p)^2 / (2(p+q+2 sqrt n)))
  E2  k* = 0  iff  (q-p)^2 < 4(p+q-1)
  E3  the law: k*/sqrt(n) has CDF F(w) = 2 F_y((1+w)+sqrt(w^2+2w)) - 1
  E4  the keygen correction: conditioning n to have exactly 2b bits moves the
      constant from 101.91 to 109.93
  E5  cost against factor ratio: k*/sqrt(n) = (sqrt(rho)-1)^2/(2 sqrt(rho))

Writes results/results.json. No cryptographic library is used: every step is
integer arithmetic plus math.isqrt.
"""

import json
import math
import random
import statistics
import time
from math import isqrt, sqrt

from sympy import isprime

MASTER_SEED = 20261202
OUT = "../results/results.json"


# ---------------------------------------------------------------- primitives

def rand_prime(b, rng):
    """Uniform over primes in [2^(b-1), 2^b) by rejection."""
    lo, hi = 1 << (b - 1), 1 << b
    while True:
        x = rng.randrange(lo, hi)
        if isprime(x):
            return x


def ceil_sqrt(n):
    a = isqrt(n)
    return a if a * a == n else a + 1


def kstar(p, q):
    """Number of Fermat increments, exactly, by the definition."""
    if p > q:
        p, q = q, p
    return (p + q) // 2 - ceil_sqrt(p * q)


def gap_form(p, q):
    """floor((sqrt q - sqrt p)^2 / 2), in floating point."""
    return math.floor((sqrt(q) - sqrt(p)) ** 2 / 2)


def gap_form_alt(p, q):
    """floor((q-p)^2 / (2(p+q+2 sqrt n))), algebraically the same quantity."""
    n = p * q
    return math.floor((q - p) ** 2 / (2 * (p + q + 2 * sqrt(n))))


# ------------------------------------------------------------- the law, exact

def F_y(z):
    """CDF of y = sqrt((1+V)/(1+U)) at z in [1, sqrt 2]."""
    a = 2 / z ** 2 - 1
    return (z * z - 1) * a + z * z * a * a / 2 + 1 - a


def cdf_w(w):
    """P(k*/sqrt(n) <= w) in the model p,q ~ U[2^(b-1), 2^b)."""
    yp = (1 + w) + sqrt(w * w + 2 * w)
    return 2 * F_y(yp) - 1


W_MAX = (sqrt(2) - 1) ** 2 / (2 * sqrt(2))          # 0.06066017...
C_MEAN = (17 - 12 * sqrt(2)) / 3                     # 0.00981241...


def quantile(q):
    lo, hi = 0.0, W_MAX
    for _ in range(200):
        mid = (lo + hi) / 2
        if cdf_w(mid) < q:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


# ---------------------------------------------------------------- experiments

def e1_identity(rng):
    rows, worst = [], 0.0
    for b in (12, 16, 20):
        mism = 0
        diff = 0.0
        for _ in range(100):
            p = rand_prime(b, rng)
            q = rand_prime(b, rng)
            if p == q:
                continue
            if p > q:
                p, q = q, p
            k = kstar(p, q)
            if gap_form(p, q) != k or gap_form_alt(p, q) != k:
                mism += 1
            diff = max(diff, abs((sqrt(q) - sqrt(p)) ** 2 / 2
                                 - (q - p) ** 2 / (2 * (p + q + 2 * sqrt(p * q)))))
        rows.append({"bits": b, "pairs": 100, "mismatches": mism,
                     "max_abs_diff_between_forms": diff})
        worst = max(worst, diff)
    return {"rows": rows, "mismatches": sum(r["mismatches"] for r in rows),
            "max_abs_diff_between_forms": worst}


def e2_zero_step(rng):
    bad, total, hits = 0, 0, 0
    for _ in range(2000):
        b = rng.choice((8, 10, 12))
        p = rand_prime(b, rng)
        q = rand_prime(b, rng)
        if p == q:
            continue
        if p > q:
            p, q = q, p
        total += 1
        k = kstar(p, q)
        crit = (q - p) ** 2 < 4 * (p + q - 1)
        if (k == 0) != crit:
            bad += 1
        if k == 0:
            hits += 1
    return {"pairs": total, "mismatches": bad, "zero_step_cases": hits}


def e3_law(rng):
    # model-level: draw U, V directly
    N = 400_000
    ws = []
    for _ in range(N):
        s = sqrt(1 + rng.random())
        t = sqrt(1 + rng.random())
        ws.append((t - s) ** 2 / (2 * s * t))
    model = {"n": N, "mean": statistics.mean(ws),
             "median": statistics.median(ws),
             "p90": statistics.quantiles(ws, n=100)[89],
             "p99": statistics.quantiles(ws, n=100)[98],
             "max": max(ws)}

    # real primes
    by_b = {}
    for b in (20, 24, 28):
        vals = []
        for _ in range(10_000):
            p = rand_prime(b, rng)
            q = rand_prime(b, rng)
            if p == q:
                continue
            if p > q:
                p, q = q, p
            vals.append(kstar(p, q) / sqrt(p * q))
        by_b[b] = {"n": len(vals), "mean": statistics.mean(vals),
                   "median": statistics.median(vals),
                   "p99": statistics.quantiles(vals, n=100)[98],
                   "max": max(vals)}

    pred = {"mean": C_MEAN, "median": quantile(0.5), "p90": quantile(0.9),
            "p99": quantile(0.99), "p999": quantile(0.999), "max": W_MAX}
    pred["mean_reciprocal"] = 1 / pred["mean"]
    for k in ("median", "p90", "p99", "p999", "max"):
        pred[k + "_reciprocal"] = 1 / pred[k]
    return {"model": model, "primes_by_b": by_b, "predicted": pred}


def e4_keygen(rng):
    """Condition on n having exactly 2b bits -- what real key generation does."""
    rows = {}
    for b in (20, 24):
        vals, n_accept, n_try = [], 0, 0
        while n_accept < 10_000:
            n_try += 1
            p = rand_prime(b, rng)
            q = rand_prime(b, rng)
            if p == q:
                continue
            n = p * q
            if n.bit_length() != 2 * b:
                continue
            n_accept += 1
            vals.append(kstar(p, q) / sqrt(n))
        rows[b] = {"n": n_accept, "acceptance": n_accept / n_try,
                   "mean": statistics.mean(vals),
                   "reciprocal": 1 / statistics.mean(vals),
                   "se_reciprocal": (statistics.pstdev(vals) / sqrt(n_accept))
                   / statistics.mean(vals) ** 2}

    # exact value of E[W | st >= sqrt 2], from the integral in the note
    ln2 = math.log(2)
    exact = (5 - 5 * sqrt(2) + 3 * ln2) / (3 * (1 - ln2))
    return {"by_b": rows, "exact": exact, "exact_reciprocal": 1 / exact,
            "unconditioned_reciprocal": 1 / C_MEAN,
            "shift_percent": 100 * (1 / exact - 1 / C_MEAN) / (1 / C_MEAN),
            "acceptance_exact": 2 - 2 * ln2}


def e5_ratio():
    rows = []
    for rho in (1.0001, 1.25, 1.5, 2, 3, 4, 10, 100, 10_000, 10 ** 6):
        w = (sqrt(rho) - 1) ** 2 / (2 * sqrt(rho))
        rows.append({"rho": rho, "w": w, "reciprocal": (1 / w) if w else None})
    return {"rows": rows}


def main():
    t0 = time.time()
    rng = random.Random(MASTER_SEED)
    res = {
        "seed": MASTER_SEED,
        "e1_identity": e1_identity(rng),
        "e2_zero_step": e2_zero_step(rng),
        "e3_law": e3_law(rng),
        "e4_keygen": e4_keygen(rng),
        "e5_ratio": e5_ratio(),
    }
    res["wall_s"] = round(time.time() - t0, 2)
    with open(OUT, "w") as f:
        json.dump(res, f, indent=1)

    print(f"E1 identity: {res['e1_identity']['mismatches']} mismatches, "
          f"max form diff {res['e1_identity']['max_abs_diff_between_forms']:.1e}")
    print(f"E2 zero-step: {res['e2_zero_step']['mismatches']} mismatches "
          f"({res['e2_zero_step']['zero_step_cases']} zero-step cases)")
    p = res["e3_law"]["predicted"]
    print(f"E3 law: mean 1/{p['mean_reciprocal']:.2f} median 1/{p['median_reciprocal']:.1f} "
          f"p99 1/{p['p99_reciprocal']:.1f} max 1/{p['max_reciprocal']:.2f}")
    for b, r in res["e3_law"]["primes_by_b"].items():
        print(f"   b={b}: mean {r['mean']:.6f} median {r['median']:.6f} "
              f"p99 {r['p99']:.6f} max {r['max']:.6f}")
    k = res["e4_keygen"]
    print(f"E4 keygen: exact 1/{k['exact_reciprocal']:.2f}, "
          f"shift {k['shift_percent']:+.2f}%")
    for b, r in k["by_b"].items():
        print(f"   b={b}: 1/{r['reciprocal']:.1f} ± {r['se_reciprocal']:.1f} "
              f"(acceptance {r['acceptance']:.3f})")
    print(f"wall {res['wall_s']} s")


if __name__ == "__main__":
    main()
