"""make_figures.py -- generates the two figures used in the report."""

import json
import math
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
RES = json.load(open(os.path.join(HERE, "..", "results", "results.json")))
OUT = os.path.join(HERE, "..", "figures")
os.makedirs(OUT, exist_ok=True)

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 9,
    "axes.edgecolor": "#444444",
    "axes.linewidth": 0.8,
    "axes.grid": True,
    "grid.color": "#dddddd",
    "grid.linewidth": 0.6,
    "figure.dpi": 220,
})

INK = "#1b2a41"
ACCENT = "#b3541e"
BLUE = "#2f6f9f"


def L(n_bits, c=1.9229):
    n = math.log(2) * n_bits
    return math.exp(c * n ** (1 / 3) * math.log(n) ** (2 / 3))


# ---------------------------------------------------------------- figure 1
bits = np.linspace(512, 4096, 500)
years = 2700.0 * np.array([L(b) for b in bits]) / L(829)

fig, ax = plt.subplots(figsize=(6.8, 4.1))
ax.semilogy(bits, years, color=INK, lw=2.4,
            label="GNFS cost model  $L_n[1/3,\\,(64/9)^{1/3}]$")

for y, label in [(1e6, "1 million core-years"), (1.38e10, "age of the universe")]:
    ax.axhline(y, color="#aaaaaa", lw=0.9, ls=":")
    ax.text(3400, y * 1.6, label, fontsize=7, color="#777777", ha="right")

marks = [(768, "RSA-768", (-8, -20), "right"),
         (829, "RSA-250", (14, -14), "left"),
         (896, "RSA-896", (14, 10), "left"),
         (2048, "RSA-2048", (12, -22), "left")]
for b, lab, off, ha in marks:
    y = 2700.0 * L(b) / L(829)
    ax.plot([b], [y], "o", ms=5.5, color=ACCENT, zorder=5,
            markeredgecolor="white", markeredgewidth=0.8)
    ax.annotate(lab, (b, y), textcoords="offset points", xytext=off,
                fontsize=7.5, color=ACCENT, fontweight="bold", ha=ha,
                arrowprops=dict(arrowstyle="-", color=ACCENT, lw=0.6,
                                shrinkA=0, shrinkB=3))

ax.set_xlabel("RSA modulus size (bits)")
ax.set_ylabel("estimated core-years (log scale)")
ax.set_title("Classical cost of factoring, calibrated at RSA-250 (829 bits, 2,700 core-years)",
             fontsize=9, color=INK, loc="left", pad=10)
ax.set_xlim(430, 4100)
ax.set_ylim(1e-1, 1e26)
ax.legend(loc="lower right", frameon=False, fontsize=8)
fig.tight_layout()
fig.savefig(os.path.join(OUT, "fig1_scaling.png"), bbox_inches="tight")
plt.close(fig)

# ---------------------------------------------------------------- figure 2
rho = [(r["bits"], r["seconds"]) for r in RES["rho"]["rows"]]
qs = [(r["bits"], r["seconds"]) for r in RES["qs"]["rows"]]
ecm = [(r["factor_bits"], r["seconds"]) for r in RES["ecm"]["rows"]]

fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.2, 3.2))

a1.semilogy([x for x, _ in rho], [max(y, 1e-4) for _, y in rho], "o-",
          color=BLUE, ms=4, lw=1.4, label="Pollard rho (Brent)")
a1.semilogy([x for x, _ in qs], [max(y, 1e-4) for _, y in qs], "s-",
          color=ACCENT, ms=4, lw=1.4, label="Quadratic sieve")
a1.set_xlabel("modulus size (bits)")
a1.set_xticks([40, 50, 60, 70, 80])
a1.minorticks_off()
a1.set_ylabel("wall-clock seconds (log)")
a1.set_title("(a) measured, CPython", fontsize=9, loc="left", color=INK)
a1.legend(frameon=False, fontsize=7.5, loc="upper left")

a2.semilogy([x for x, _ in ecm], [max(y, 1e-4) for _, y in ecm], "^-",
            color="#4a7c59", ms=6, lw=1.4)
for i, (x, y) in enumerate(ecm):
    off = (8, -4) if i == 0 else ((-6, -14) if i == len(ecm) - 1 else (0, -14))
    ha = "left" if i == 0 else ("right" if i == len(ecm) - 1 else "center")
    a2.annotate(f"{y:.2f}s", (x, y), textcoords="offset points", xytext=off,
                fontsize=7, ha=ha)
a2.set_xlabel("size of the smallest prime factor (bits)")
a2.set_ylabel("wall-clock seconds (log)")
a2.set_title("(b) ECM, stage 1", fontsize=9, loc="left", color=INK)
a2.set_xticks([x for x, _ in ecm])
a2.set_ylim(0.04, 6)

fig.tight_layout()
fig.savefig(os.path.join(OUT, "fig2_benchmarks.png"), bbox_inches="tight")
plt.close(fig)
print("figures written")
