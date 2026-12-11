"""Labelled schematic of the v2 inter-spar rib (true NACA 2412 geometry from rib_v2.geometry).

uv run python -m rib_v2.plot_schematic  -> figures/rib_schematic.png
Panels: (a) side elevation in the wing section with loads and supports,
        (b) section A-A through the rib (C-section, skin, rivets, BCs),
        (c) 3D view of the formed rib.
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, FancyArrowPatch, Polygon, Rectangle

from apdl_pipeline.paths import REPO_ROOT
from rib_v2.geometry import hole_layout, naca_camber, naca_thickness, rib_edge
from rib_v2.reference import Reference

INK, MUTED, LIGHT = "#1f1f1e", "#6b6a64", "#d9d8d2"
WEB, FLANGE, SPAR, SKIN = "#cde2fb", "#2a78d6", "#5f5e58", "#9a9890"
AIR, CRUSH, BC = "#2a78d6", "#eb6834", "#1baf7a"


def label(ax, text, xy, xytext, **kw):
    ax.annotate(text, xy=xy, xytext=xytext, fontsize=8.5, color=INK,
                arrowprops=dict(arrowstyle="-", color=MUTED, lw=0.8), **kw)


def airfoil(ref, n=300):
    r = ref.rib
    xs = (1 - np.cos(np.linspace(0, np.pi, n))) / 2
    up, lo = [], []
    for xc in xs:
        yt = naca_thickness(xc, r.naca_t)
        yc, _ = naca_camber(xc, r.naca_m, r.naca_p)
        up.append((xc * r.chord, (yc + yt) * r.chord))
        lo.append((xc * r.chord, (yc - yt) * r.chord))
    return np.array(up), np.array(lo)


def side_view(ax, ref):
    r = ref.rib
    x0 = r.x_front * r.chord
    L = r.length
    up, lo = airfoil(ref)
    ax.plot(up[:, 0], up[:, 1], color=SKIN, lw=1.6)
    ax.plot(lo[:, 0], lo[:, 1], color=SKIN, lw=1.6)
    # nose and tail ribs (outline only)
    for xa, xb in ((0, x0), (x0 + L, r.chord)):
        m = (up[:, 0] >= xa) & (up[:, 0] <= xb)
        ax.fill_between(up[m, 0], lo[m, 1], up[m, 1], color=LIGHT, alpha=0.35, lw=0)
    xs = np.linspace(0, L, 200)
    top = np.array([rib_edge(v, r)[0] for v in xs])
    bot = np.array([rib_edge(v, r)[1] for v in xs])
    ax.fill_between(xs + x0, bot, top, color=WEB, lw=0)
    ax.plot(xs + x0, top, color=FLANGE, lw=3.2, solid_capstyle="butt")
    ax.plot(xs + x0, bot, color=FLANGE, lw=3.2, solid_capstyle="butt")
    holes = hole_layout(r, 3, 0.5)
    for h in holes:
        ax.add_patch(Circle((h.xc + x0, h.yc), h.d / 2, facecolor="white", edgecolor=FLANGE, lw=1.2))
    # spars
    for xs_ in (x0, x0 + L):
        yt, yb = rib_edge(xs_ - x0, r)
        ax.add_patch(Rectangle((xs_ - 4, yb - 6), 8, yt - yb + 12, color=SPAR))
    # air load arrows (up) on both caps
    for xa in np.linspace(40, L - 40, 9):
        yt, yb = rib_edge(xa, r)
        s = 1.0 - 0.45 * xa / L
        for y0, k in ((yt, 1.0), (yb, 0.45)):
            ax.add_patch(FancyArrowPatch((xa + x0, y0 - 2 - 44 * s * k), (xa + x0, y0 - 2),
                                         arrowstyle="-|>", mutation_scale=7, color=AIR, lw=1.1))
    # crushing arrows (inward), drawn outside the skin
    for xa in np.linspace(80, L - 80, 6):
        yt, yb = rib_edge(xa, r)
        ax.add_patch(FancyArrowPatch((xa + x0 + 14, yt + 52), (xa + x0 + 14, yt + 10),
                                     arrowstyle="-|>", mutation_scale=8, color=CRUSH, lw=1.6))
        ax.add_patch(FancyArrowPatch((xa + x0 + 14, yb - 52), (xa + x0 + 14, yb - 10),
                                     arrowstyle="-|>", mutation_scale=8, color=CRUSH, lw=1.6))
    # spar supports (BC triangles)
    for xs_ in (x0, x0 + L):
        _, yb = rib_edge(xs_ - x0, r)
        ax.add_patch(Polygon([(xs_, yb - 8), (xs_ - 12, yb - 30), (xs_ + 12, yb - 30)], color=BC))

    # labels
    h0, h1, h2 = holes
    label(ax, "Leading edge", (5, 5), (-60, 95))
    label(ax, "Trailing edge", (r.chord - 5, 0), (r.chord - 170, -105))
    label(ax, "Nose region (nose rib, not modelled)", (150, 40), (-40, 150))
    label(ax, "Trailing-edge region (not modelled)", (1300, 15), (1230, 95))
    label(ax, "Front spar\n(x = 0.20c)", (x0, 60), (x0 - 175, 95))
    label(ax, "Rear spar\n(x = 0.65c)", (x0 + L, 30), (x0 + L + 40, 75))
    xu = 1150
    label(ax, "Upper skin", (xu, up[np.argmin(abs(up[:, 0] - xu)), 1]), (xu - 60, 160))
    label(ax, "Lower skin", (xu, lo[np.argmin(abs(lo[:, 0] - xu)), 1]), (xu + 30, -110))
    label(ax, "Upper cap flange (skin riveted here)", (x0 + 335, rib_edge(335, r)[0]), (x0 + 150, 190))
    label(ax, "Lower cap flange", (x0 + 470, rib_edge(470, r)[1]), (x0 + 420, -150))
    ax.text(x0 + 225, -42, "Web (t = 0.5–1.6 mm)", fontsize=8.5, color=INK, ha="center")
    label(ax, "Lightening holes\n(d = r_d × local depth)", (h0.xc + x0, h0.yc - h0.d / 2), (x0 + 110, -160))
    label(ax, "Spar support\nUY = UZ = 0", (x0, rib_edge(0, r)[1] - 30), (x0 - 150, -160))

    # dimensions
    yd = -205
    ax.annotate("", (x0, yd), (x0 + L, yd), arrowprops=dict(arrowstyle="<->", color=MUTED, lw=0.9))
    ax.text(x0 + L / 2, yd - 18, f"inter-spar length {L:.0f} mm", ha="center", fontsize=8.5, color=INK)
    ax.annotate("", (0, yd - 45), (r.chord, yd - 45), arrowprops=dict(arrowstyle="<->", color=MUTED, lw=0.9))
    ax.text(r.chord / 2, yd - 63, f"chord c = {r.chord:.0f} mm (NACA 2412)", ha="center", fontsize=8.5, color=INK)
    d0 = rib_edge(0, r)
    ax.text(x0 + 10, 0.5 * (d0[0] + d0[1]) - 70, f"depth\n{d0[0] - d0[1]:.0f} mm", fontsize=7.5, color=MUTED)
    dL = rib_edge(L, r)
    ax.text(x0 + L - 12, dL[1] + 8, f"depth\n{dL[0] - dL[1]:.0f} mm", fontsize=7.5, color=MUTED, ha="right")

    # legend for loads
    ax.add_patch(FancyArrowPatch((40, 255), (40, 285), arrowstyle="-|>", mutation_scale=8, color=AIR))
    ax.text(55, 262, "Air load (LC1): suction + pressure, ΔCp-shaped, acts up on both caps", fontsize=8.5, color=INK)
    ax.add_patch(FancyArrowPatch((40, 245), (40, 215), arrowstyle="-|>", mutation_scale=8, color=CRUSH))
    ax.text(55, 222, "Crushing / Brazier load (LC2): skins squeeze the rib inward", fontsize=8.5, color=INK)
    # axes
    ax.add_patch(FancyArrowPatch((-110, -170), (-40, -170), arrowstyle="-|>", mutation_scale=8, color=INK))
    ax.add_patch(FancyArrowPatch((-110, -170), (-110, -100), arrowstyle="-|>", mutation_scale=8, color=INK))
    ax.text(-35, -176, "X (chord)", fontsize=8, color=INK)
    ax.text(-125, -92, "Y", fontsize=8, color=INK)
    ax.text(-140, -195, "Z out of page (span)", fontsize=7.5, color=MUTED)

    ax.set_xlim(-160, r.chord + 60)
    ax.set_ylim(-285, 300)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title("(a) Side view: inter-spar rib inside the NACA 2412 wing section", loc="left", fontsize=11, color=INK)


def section_view(ax):
    """Section A-A: web (vertical), flanges bent into +Z, skin on flanges, rivets at mid-flange."""
    h, fw, t = 160.0, 15.0, 2.0  # exaggerated thickness for visibility
    ax.add_patch(Rectangle((0, -h / 2), t, h, color=FLANGE))                     # web
    ax.add_patch(Rectangle((0, h / 2 - t), fw, t, color=FLANGE))                 # top flange
    ax.add_patch(Rectangle((0, -h / 2), fw, t, color=FLANGE))                    # bottom flange
    ax.add_patch(Rectangle((-30, h / 2), 80, 3, color=SKIN))                     # upper skin
    ax.add_patch(Rectangle((-30, -h / 2 - 3), 80, 3, color=SKIN))                # lower skin
    for y in (h / 2 - 1, -h / 2 + 1):
        ax.plot([fw / 2, fw / 2], [y - 4, y + 6] if y > 0 else [y - 6, y + 4], color=INK, lw=2.2)  # rivet
    ax.text(30, h / 2 + 40, "web edge: held sideways (UZ = 0),\nhinged or clamped (ROTX = 0)", fontsize=8, color=BC)
    ax.text(30, -h / 2 - 50, "web edge: held sideways (UZ = 0),\nhinged or clamped (ROTX = 0)", fontsize=8, color=BC)
    ax.plot([t + 1, 29], [h / 2 + 5, h / 2 + 40], color=BC, lw=0.8)
    ax.plot([t + 1, 29], [-h / 2 - 3, -h / 2 - 38], color=BC, lw=0.8)
    label(ax, "Web", (t, 10), (22, 18))
    label(ax, "Cap flange\n15 mm (bent 90°)", (fw - 2, h / 2 - 1), (30, h / 2 - 40))
    label(ax, "Skin (continues to\nneighbouring bays)", (45, h / 2 + 2), (55, h / 2 + 12))
    ax.add_patch(FancyArrowPatch((t / 2, h / 2 + 55), (t / 2, h / 2 + 8), arrowstyle="-|>", mutation_scale=9, color=CRUSH, lw=1.6))
    ax.add_patch(FancyArrowPatch((t / 2, -h / 2 - 50), (t / 2, -h / 2 - 8), arrowstyle="-|>", mutation_scale=9, color=CRUSH, lw=1.6))
    ax.add_patch(FancyArrowPatch((-12, -5), (-12, 35), arrowstyle="-|>", mutation_scale=9, color=AIR, lw=1.4))
    ax.text(-42, 40, "net air\nload", fontsize=8, color=AIR)
    # axes
    ax.add_patch(FancyArrowPatch((-25, -h / 2 + 15), (5, -h / 2 + 15), arrowstyle="-|>", mutation_scale=8, color=INK))
    ax.text(7, -h / 2 + 12, "Z (span)", fontsize=8, color=INK)
    ax.text(-25, -h / 2 + 30, "Y", fontsize=8, color=INK)
    ax.add_patch(FancyArrowPatch((-25, -h / 2 + 15), (-25, -h / 2 + 30), arrowstyle="-|>", mutation_scale=8, color=INK))
    ax.text(-45, -h / 2 - 118, "One-sided formed C-section.\nLoads act in the web plane. The real skin\njoint lies between hinged and clamped,\nso both are solved.",
            fontsize=7.5, color=MUTED)
    ax.set_xlim(-50, 110)
    ax.set_ylim(-h / 2 - 120, h / 2 + 75)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title("(b) Section A–A (thickness exaggerated)", loc="left", fontsize=11, color=INK)


def iso_view(ax, ref):
    r = ref.rib
    L, fw = r.length, r.flange_w
    xs = np.linspace(0, L, 120)
    top = np.array([rib_edge(v, r)[0] for v in xs])
    bot = np.array([rib_edge(v, r)[1] for v in xs])
    # web outline + holes
    ax.plot(xs, np.zeros_like(xs), top, color=FLANGE, lw=1)
    ax.plot(xs, np.zeros_like(xs), bot, color=FLANGE, lw=1)
    for edge in (top, bot):
        X, Z = np.meshgrid(xs, [0, fw])
        Y = np.vstack([edge, edge])
        ax.plot_surface(X, Z, Y, color=FLANGE, alpha=0.55, linewidth=0)
    for xe in (0, L):
        yt, yb = rib_edge(xe, r)
        Zs, Ys = np.meshgrid([0, fw], [yb, yt])
        ax.plot_surface(np.full_like(Zs, xe), Zs, Ys, color=SPAR, alpha=0.45, linewidth=0)
    Xw, Yw = np.meshgrid(xs, np.linspace(0, 1, 30))
    Ytop = np.interp(Xw, xs, top); Ybot = np.interp(Xw, xs, bot)
    Yg = Ybot + Yw * (Ytop - Ybot)
    mask = np.zeros_like(Yg, bool)
    for h in hole_layout(r, 3, 0.5):
        mask |= (Xw - h.xc) ** 2 + (Yg - h.yc) ** 2 < (h.d / 2) ** 2
    Yg = np.where(mask, np.nan, Yg)
    ax.plot_surface(Xw, np.zeros_like(Xw), Yg, color=WEB, alpha=0.9, linewidth=0)
    for h in hole_layout(r, 3, 0.5):
        th = np.linspace(0, 2 * np.pi, 80)
        ax.plot(h.xc + h.d / 2 * np.cos(th), np.zeros_like(th), h.yc + h.d / 2 * np.sin(th), color=FLANGE, lw=1)
    ax.text(L / 2, fw, top.max() + 25, "cap flange", fontsize=8, color=INK)
    ax.text(-60, fw, top.max() + 35, "end flange\n(to front spar)", fontsize=8, color=INK)
    ax.text(L / 2, 0, -95, "web with lightening holes", fontsize=8, color=INK)
    ax.set_box_aspect((L, 120, top.max() - bot.min()))
    ax.view_init(elev=18, azim=-62)
    ax.set_axis_off()
    ax.set_title("(c) 3D view of the formed rib", loc="left", fontsize=11, color=INK)


def main():
    ref = Reference()
    fig = plt.figure(figsize=(14, 10))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.1, 1], width_ratios=[1, 1.9], hspace=0.02)
    side_view(fig.add_subplot(gs[0, :]), ref)
    section_view(fig.add_subplot(gs[1, 0]))
    iso_view(fig.add_subplot(gs[1, 1], projection="3d"), ref)
    fig.suptitle("CS-23 light-aircraft inter-spar wing rib (v2 model): geometry, loads and supports",
                 fontsize=13, color=INK, x=0.02, ha="left")
    out = REPO_ROOT / "figures" / "rib_schematic.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=170, bbox_inches="tight")
    print(out)


if __name__ == "__main__":
    main()
