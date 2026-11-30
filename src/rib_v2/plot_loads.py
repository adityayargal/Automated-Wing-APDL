"""Figure: running loads on the cap rivet lines (LC1 air, LC3 air + crushing) at limit load.

uv run python -m rib_v2.plot_loads  -> figures/v2_day1/cap_loads_limit.png
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.integrate import quad

from apdl_pipeline.paths import REPO_ROOT
from rib_v2.loads import dcp, load_set
from rib_v2.reference import Reference

TOP, BOT = "#2a78d6", "#eb6834"          # categorical slots 1, 2 (light theme)
INK, MUTED, GRID = "#1f1f1e", "#6b6a64", "#e6e5e0"


def main():
    ref = Reference()
    r = ref.rib
    x = np.linspace(1, r.length - 1, 400)
    ls1 = load_set(ref, "LC1", "limit")
    ls3 = load_set(ref, "LC3", "limit")
    g = lambda xx: dcp(r.x_front + xx / r.chord, ls1.cl_a, ls1.cl_c)
    G = quad(g, 0, r.length)[0]
    shape = np.array([g(v) for v in x]) / G           # 1/mm, integrates to 1
    air_top, air_bot = ls1.P_air_top * shape, ls1.P_air_bot * shape
    crush = ls3.W_crush / r.length

    fig, axs = plt.subplots(1, 2, figsize=(11, 3.6), sharey=False)
    for ax in axs:
        ax.axhline(0, color=MUTED, lw=0.8)
        ax.grid(axis="y", color=GRID, lw=0.6)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        for s in ("left", "bottom"):
            ax.spines[s].set_color(MUTED)
        ax.tick_params(colors=MUTED, labelsize=8)
        ax.set_xlabel("x from front spar (mm)", color=INK, fontsize=9)
        ax.set_xlim(0, r.length)

    a = axs[0]
    a.plot(x, air_top, color=TOP, lw=2, label=f"upper cap ({ls1.P_air_top:.0f} N total)")
    a.plot(x, air_bot, color=BOT, lw=2, label=f"lower cap ({ls1.P_air_bot:.0f} N total)")
    a.set_ylabel("running load, + up (N/mm)", color=INK, fontsize=9)
    a.set_title("LC1 air load (limit): thin-airfoil ΔCp shape", color=INK, fontsize=10, loc="left")
    a.legend(frameon=False, fontsize=8, labelcolor=INK)

    b = axs[1]
    b.plot(x, air_top - crush, color=TOP, lw=2, label="upper cap: air − crushing")
    b.plot(x, air_bot + crush, color=BOT, lw=2, label="lower cap: air + crushing")
    b.set_title(f"LC3 net cap load (limit): crushing {ls3.W_crush:.0f} N per cap dominates",
                color=INK, fontsize=10, loc="left")
    b.legend(frameon=False, fontsize=8, labelcolor=INK)

    fig.tight_layout()
    out = REPO_ROOT / "figures" / "v2_day1" / "cap_loads_limit.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=150)
    print(out)


if __name__ == "__main__":
    main()
