"""make_figures.py -- figures for the audit note."""

import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(os.path.join(HERE, "..", "results", "results.json")))
OUT = os.path.join(HERE, "..", "figures")
os.makedirs(OUT, exist_ok=True)

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9,
    "axes.edgecolor": "#444444", "axes.linewidth": 0.8,
    "axes.grid": True, "grid.color": "#e2e2e2", "grid.linewidth": 0.6,
    "figure.dpi": 220,
})
INK, ACC, BLUE, GREEN = "#1b2a41", "#b3541e", "#2f6f9f", "#4a7c59"

# ---------------------------------------------------------------- fig 1
poly = R["e1b_sieving"]["rows"]
ctrl = R["e1c_control"]["rows"]
u = [r["u_median"] for r in poly]
ratio = [r["ratio"] for r in poly]
err = [r["ratio"] * r["poisson_rel_error"] for r in poly]

fig, ax = plt.subplots(figsize=(5.6, 3.5))
ax.errorbar(u, ratio, yerr=err, fmt="o-", color=ACC, ms=5, lw=1.5,
            capsize=3, label="sieve values $Q(x)$ (measured)")
cu = [r["predicted_rate"] for r in ctrl]  # placeholder, replaced below
# control points: x = u implied by B and median size (approx 4.07 / 4.64)
cu_x = [4.066, 4.637]
cu_y = [r["ratio"] for r in ctrl]
cu_e = [r["ratio"] * r["poisson_rel_error"] for r in ctrl]
ax.errorbar(cu_x, cu_y, yerr=cu_e, fmt="s", color=BLUE, ms=6, capsize=3,
            label="random integers, matched size")
ax.axhline(1.0, color=INK, lw=1.0, ls="--")
ax.text(3.05, 1.04, "heuristic  $\\rho(u)$", fontsize=7.5, color=INK)
ax.set_xlabel("$u = \\ln Q / \\ln B$")
ax.set_ylabel("measured density / $\\rho(u)$")
ax.set_ylim(0, 1.25)
ax.set_title("Smoothness density falls short of the Dickman prediction",
             fontsize=9, color=INK, loc="left")
ax.legend(frameon=False, fontsize=7.5, loc="lower left")
fig.tight_layout()
fig.savefig(os.path.join(OUT, "fig1_smoothness.png"), bbox_inches="tight")
plt.close(fig)

# ---------------------------------------------------------------- fig 2
fig, ax = plt.subplots(figsize=(5.8, 3.5))
colors = [ACC, BLUE, GREEN]
for c, col in zip(R["e4_coppersmith"]["configs"], colors):
    xs = [r["x_bits"] for r in c["rows"]]
    ys = [r["success_rate"] for r in c["rows"]]
    ax.plot(xs, ys, "o-", color=col, ms=5, lw=1.4, label=f"m={c['m']}, t={c['t']}")
    ax.axvline(c["predicted_bits"], color=col, lw=0.9, ls=":")
ax.set_xlabel("unknown-root bound  $\\log_2 X$   (512-bit modulus)")
ax.set_ylabel("success rate (5 trials)")
ax.set_ylim(-0.05, 1.08)
ax.set_title("Coppersmith: measured boundary vs the determinant prediction (dotted)",
             fontsize=9, color=INK, loc="left")
ax.legend(frameon=False, fontsize=7.5, loc="lower left")
fig.tight_layout()
fig.savefig(os.path.join(OUT, "fig2_coppersmith.png"), bbox_inches="tight")
plt.close(fig)

# ---------------------------------------------------------------- fig 3
rows = R["e3_lll"]["rows"]
n = [r["n"] for r in rows]
med = [r["median"] for r in rows]
lo = [r["q25"] for r in rows]
hi = [r["q75"] for r in rows]

fig, ax = plt.subplots(figsize=(5.6, 3.3))
ax.fill_between(n, lo, hi, color=BLUE, alpha=0.18, label="interquartile range")
ax.plot(n, med, "o-", color=BLUE, ms=5, lw=1.5, label="median root-Hermite factor")
ax.axhline(2 ** 0.25, color=ACC, lw=1.2, ls="--", label="LLL worst-case bound $2^{1/4}$")
ax.set_xlabel("lattice dimension $n$")
ax.set_ylabel("$\\delta = (\\|b_1\\|/\\det^{1/n})^{1/n}$")
ax.set_ylim(0.95, 1.22)
ax.set_title("LLL on random bases is far better than its worst-case guarantee",
             fontsize=9, color=INK, loc="left")
ax.legend(frameon=False, fontsize=7.5, loc="center right")
fig.tight_layout()
fig.savefig(os.path.join(OUT, "fig3_lll.png"), bbox_inches="tight")
plt.close(fig)
print("figures written")
