"""make_figure.py -- CDF of the normalised Fermat cost, theory against primes."""

import os
import random

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

import law

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "figures")
os.makedirs(OUT, exist_ok=True)

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9,
    "axes.edgecolor": "#444444", "axes.linewidth": 0.8,
    "axes.grid": True, "grid.color": "#e2e2e2", "grid.linewidth": 0.6,
    "figure.dpi": 220,
})
INK, ACC, BLUE, GREEN = "#1b2a41", "#b3541e", "#2f6f9f", "#4a7c59"

rng = random.Random(4242)
vals = []
for _ in range(20_000):
    p = law.rand_prime(24, rng)
    q = law.rand_prime(24, rng)
    if p == q:
        continue
    if p > q:
        p, q = q, p
    vals.append(law.kstar(p, q) / (p * q) ** 0.5)
vals.sort()

w = np.linspace(1e-6, law.W_MAX * 0.999, 400)
cdf = np.array([law.cdf_w(x) for x in w])

fig, ax = plt.subplots(figsize=(5.6, 3.4))

ax.plot(w, cdf, color=INK, lw=1.6, label="closed form")
ax.step(vals, np.arange(1, len(vals) + 1) / len(vals), where="post",
        color=ACC, lw=1.0, alpha=0.85,
        label="20 000 random 24-bit primes")

marks = [
    (law.quantile(0.5), "median", r"$\sqrt{n}$/203", BLUE, 0.03),
    (law.C_MEAN, "mean", r"$\sqrt{n}$/102", GREEN, 0.03),
    (law.quantile(0.99), "99%", r"$\sqrt{n}$/20", "#7a4f9e", 0.30),
    (law.W_MAX, "max", r"$\sqrt{n}$/16.5", "#666666", 0.30),
]
for x, lab, sub, col, y0 in marks:
    ax.axvline(x, color=col, lw=0.9, ls="--", alpha=0.85)
    ax.text(x - 0.0006, y0, lab + "\n" + sub, rotation=90, fontsize=7,
            color=col, ha="right", va="bottom", linespacing=1.3)

ax.set_xlabel(r"$k^*/\sqrt{n}$")
ax.set_ylabel("cumulative probability")
ax.set_xlim(0, 0.064)
ax.set_ylim(0, 1.02)
ax.legend(loc="lower right", frameon=True, facecolor="white", edgecolor="none",
          framealpha=0.92, fontsize=8)
ax.set_title("Fermat cost of a random semiprime is a bounded law, not a heavy tail",
             fontsize=9.5, color=INK, loc="left")
fig.tight_layout()
fig.savefig(os.path.join(OUT, "fig1_cdf.png"))
print("wrote", os.path.join(OUT, "fig1_cdf.png"), len(vals), "samples")
