"""Figures for the surrogate study (static PNGs in figures/v2_surrogate).  uv run rib-figures"""
import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from apdl_pipeline.paths import REPO_ROOT
from rib_v2.dataset import read
from rib_v2.surrogate import load_or_train

DATA, FIG = REPO_ROOT / "data" / "v2_surrogate", REPO_ROOT / "figures" / "v2_surrogate"
C = {"clamped": "#2a78d6", "hinged": "#eb6834"}
MK = {"clamped": "o", "hinged": "s"}
INK, MUTED, GRID = "#1f1f1e", "#6b6a64", "#e6e5e0"


def style(ax, xl, yl, title):
    ax.grid(color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(MUTED)
    ax.tick_params(colors=MUTED, labelsize=8)
    ax.set_xlabel(xl, color=INK, fontsize=9)
    ax.set_ylabel(yl, color=INK, fontsize=9)
    ax.set_title(title, color=INK, fontsize=10, loc="left")


def save(fig, name):
    FIG.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(FIG / name, dpi=160)
    plt.close(fig)
    print(FIG / name)


def nasa():
    R = [r for r in json.loads((DATA / "nasa_cr132548.json").read_text()) if r["esize_mm"] == 4.0]
    x = [r["d_over_b"] for r in R]
    fig, ax = plt.subplots(figsize=(6, 3.8))
    ax.plot(x, [r["T_fe_lb"] for r in R], "-o", color=C["clamped"], lw=2, ms=7, label="our ANSYS model")
    ax.plot(x, [r["T_nasa_analysis_lb"] for r in R], "--", color=MUTED, lw=2, label="NASA analysis")
    ax.plot(x, [r["T_nasa_test_lb"] for r in R], "s", color=C["hinged"], ms=8, label="NASA physical test")
    ax.set_ylim(0, 6000)
    style(ax, "hole diameter / plate width", "buckling load T (lb)", "Validation: NASA CR-132548, clamped plate in shear")
    ax.legend(frameon=False, fontsize=8, labelcolor=INK)
    save(fig, "nasa_validation.png")


def parity():
    sur = load_or_train()
    te = [r for r in read() if r["ok"] and r["group"] == "test"]
    fig, ax = plt.subplots(figsize=(5, 4.8))
    lim = [1e9, 0]
    for s in C:
        rs = [r for r in te if r["support"] == s]
        y = np.array([r["lam1"] for r in rs])
        p = sur.predict(rs, s) * np.array([r["E"] * r["t"] ** 3 / (r["P"] * r["h"]) for r in rs])
        lim = [min(lim[0], y.min(), p.min()), max(lim[1], y.max(), p.max())]
        ax.loglog(y, p, MK[s], color=C[s], ms=7, mec="white", mew=1, ls="none", label=f"{s} web edge ({len(rs)} ribs)")
    lim = [lim[0] * 0.7, lim[1] * 1.4]
    ax.plot(lim, lim, color=MUTED, lw=1)
    ax.set_xlim(lim), ax.set_ylim(lim)
    style(ax, "buckling factor from ANSYS", "buckling factor from surrogate", "Ribs the surrogate never saw")
    ax.legend(frameon=False, fontsize=8, labelcolor=INK, loc="upper left")
    save(fig, "parity_unseen_ribs.png")


def trend():
    sur = load_or_train()
    rd = np.linspace(0.2, 0.6, 41)
    fig, axs = plt.subplots(1, 2, figsize=(9.5, 3.8), sharey=True)
    for ax, phi, t in zip(axs, (0.05, 0.75), ("Outboard rib: almost no crushing (5%)", "Inboard rib: mostly crushing (75%)")):
        for s in C:
            base = sur.predict([dict(n=0, rd=0, th=0.005, phi=phi, fwh=0.094)], s)[0]
            for n, ls in ((1, "-"), (3, "--")):
                y = sur.predict([dict(n=n, rd=v, th=0.005, phi=phi, fwh=0.094) for v in rd], s) / base
                ax.plot(rd, y, ls, color=C[s], lw=2, label=f"{s}, {n} hole{'s' if n > 1 else ''}")
        ax.axhline(1, color=MUTED, lw=0.8)
        style(ax, "hole diameter / local depth", "buckling factor / solid web" if phi < .5 else "", t)
    axs[0].set_ylim(0, None)
    axs[0].legend(frameon=False, fontsize=8, labelcolor=INK)
    save(fig, "hole_size_trend.png")


def span():
    R = [r for r in json.loads((DATA / "designs.json").read_text()) if r["level"] == "limit"]
    wings = list(dict.fromkeys(r["wing"] for r in R))
    fig, axs = plt.subplots(1, len(wings), figsize=(9.5, 3.8), sharey=True)
    for ax, w in zip(axs, wings):
        for s in C:
            rs = [r for r in R if r["wing"] == w and r["support"] == s]
            for kind, ls in (("solid", ":"), ("holed", "-")):
                pts = [(r["eta"], r["gauge"][kind]["mass_g"]) for r in rs if r["gauge"][kind]]
                ax.plot(*zip(*pts), ls, marker=MK[s], color=C[s], lw=2, ms=6, label=f"{s}, {kind}")
        style(ax, "position along the half-span (0 = root)", "rib web mass (g)" if w == wings[0] else "", f"Lightest rib, {w} wing (limit load)")
    axs[0].set_ylim(0, None)
    axs[0].legend(frameon=False, fontsize=8, labelcolor=INK)
    save(fig, "span_designs.png")


def models():
    V = json.loads((DATA / "validation.json").read_text())["hinged"]
    fig, axs = plt.subplots(1, 2, figsize=(10, 3.9))
    ax = axs[0]
    lc = V["learning_curve"]
    for key, name, c, m in (("gp_mean_err_pct", "Gaussian process", C["clamped"], "o"),
                            ("gb_mean_err_pct", "gradient boosting", C["hinged"], "s")):
        ax.plot([d["runs"] for d in lc], [d[key] for d in lc], "-", marker=m, color=c, lw=2, ms=7, label=name)
    ax.set_ylim(0, None)
    style(ax, "ANSYS runs used for training", "mean error on unseen ribs (%)", "How many runs are needed")
    ax.legend(frameon=False, fontsize=8, labelcolor=INK)
    ax = axs[1]
    names = {"gaussian_process": "Gaussian process", "gradient_boosting_tuned": "gradient boosting\n(tuned)", "quadratic_fit": "quadratic fit"}
    v = [V["models"][k]["unseen_ribs"]["mape_pct"] for k in names]
    ax.barh(range(3), v, height=0.5, color=C["clamped"])
    for i, x in enumerate(v):
        ax.text(x + 0.12, i, f"{x:.1f}%", va="center", color=INK, fontsize=9)
    ax.set_yticks(range(3), names.values())
    ax.invert_yaxis()
    style(ax, "mean error on unseen ribs (%)", "", "Same data, three models")
    ax.grid(axis="y", visible=False)
    save(fig, "model_comparison.png")


def main():
    nasa(), parity(), trend(), models()
    if (DATA / "designs.json").exists():
        span()
    else:
        print("span_designs.png skipped: run `uv run rib-optimise` first")


if __name__ == "__main__":
    main()
