"""Plot the first buckling mode (web out-of-plane displacement) of saved rib runs.

Reads runs/v2/<case>/rib.rst through a short MAPDL POST1 batch (no re-solve), exports node
coordinates and UZ of mode 1, and draws a contour of the web (Z = 0) with holes masked.
Usage: uv run python -m rib_v2.plot_modes case1 case2 ...   -> figures/v2_day1/mode1_<case>.png
"""
import json
import re
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.tri as mtri
import numpy as np

from apdl_pipeline.paths import REPO_ROOT, RUN_ROOT
from apdl_pipeline.runner import run_raw
from rib_v2.geometry import hole_layout, rib_edge
from rib_v2.reference import Reference

FIG = REPO_ROOT / "figures" / "v2_day1"

EXPORT = """/BATCH
/POST1
FILE,rib,rst
SET,1,{mode}
ALLSEL
/HEADER,OFF,OFF,OFF,OFF,OFF,OFF
/PAGE,10000000,,10000000
/FORMAT,,G,16,8
/OUTPUT,mode_nodes,txt
NLIST,ALL,,,COORD
/OUTPUT
/OUTPUT,mode_u,txt
PRNSOL,U,COMP
/OUTPUT
FINISH
/EXIT,ALL
"""


_NUM = re.compile(r"[-+]?\d*\.\d+(?:[EeDd][-+]?\d+)?|[-+]?\d+")


def _table(path, ncol):
    """Parse MAPDL listings. Fields can run together (e.g. '0.21E-005-0.18E-005'), so split by regex."""
    out = {}
    for line in path.read_text(errors="ignore").splitlines():
        m = re.match(r"\s*(\d+)\s+(.*)", line)
        if not m:
            continue
        vals = _NUM.findall(m.group(2).replace("D", "E"))
        if len(vals) >= ncol - 1:
            out[int(m.group(1))] = [float(v) for v in vals[: ncol - 1]]
    return out


def export(case: str, mode: int = 1):
    wd = RUN_ROOT / "v2" / case
    inp = wd / "export_mode.inp"
    inp.write_bytes(EXPORT.format(mode=mode).replace("\n", "\r\n").encode("ascii"))
    rc = run_raw(inp, wd / "export_mode.out", "exportmode", wd)
    if rc != 0:
        raise RuntimeError(f"export failed for {case}")
    xyz = _table(wd / "mode_nodes.txt", 4)
    u = _table(wd / "mode_u.txt", 4)
    return xyz, u


def plot(case: str, ax=None):
    rec = json.loads((RUN_ROOT / "v2" / case / "results.json").read_text())
    ref = Reference()
    xyz, u = export(case)
    ids = [n for n in xyz if n in u and abs(xyz[n][2]) < 1e-6]
    x = np.array([xyz[n][0] for n in ids]); y = np.array([xyz[n][1] for n in ids])
    uz = np.array([u[n][2] for n in ids])
    uz = uz / np.max(np.abs(uz))
    tri = mtri.Triangulation(x, y)
    xc = x[tri.triangles].mean(axis=1); yc = y[tri.triangles].mean(axis=1)
    mask = np.zeros(len(xc), bool)
    for h in hole_layout(ref.rib, rec["n_holes"], rec["r_d"], rec.get("offset", 0.0)) if rec["n_holes"] else []:
        mask |= (xc - h.xc) ** 2 + (yc - h.yc) ** 2 < (h.d / 2) ** 2
    top = np.array([rib_edge(v, ref.rib)[0] for v in xc]); bot = np.array([rib_edge(v, ref.rib)[1] for v in xc])
    mask |= (yc > top + 0.5) | (yc < bot - 0.5)
    tri.set_mask(mask)
    own = ax is None
    if own:
        fig, ax = plt.subplots(figsize=(10, 3.4))
    cs = ax.tricontourf(tri, uz, levels=np.linspace(-1, 1, 21), cmap="RdBu_r")
    xs = np.linspace(0, ref.rib.length, 200)
    ax.plot(xs, [rib_edge(v, ref.rib)[0] for v in xs], "k-", lw=1)
    ax.plot(xs, [rib_edge(v, ref.rib)[1] for v in xs], "k-", lw=1)
    ax.set_aspect("equal")
    rot = "cap ROTX=0" if rec.get("cap_rotx") else "cap ROTX free"
    holes = f"{rec['n_holes']} holes r_d={rec['r_d']}" if rec["n_holes"] else "solid web"
    ax.set_title(f"{case}: {rec['case']} {rec['level']}, t={rec['t_web']} mm, {holes}, {rot}   "
                 f"λ1 = {rec['lambda_1']:.2f}", fontsize=9)
    ax.set_xlabel("x from front spar (mm)"); ax.set_ylabel("y (mm)")
    if own:
        fig.colorbar(cs, ax=ax, fraction=0.025, label="mode 1 UZ (normalised)")
        FIG.mkdir(parents=True, exist_ok=True)
        out = FIG / f"mode1_{case}.png"
        fig.tight_layout(); fig.savefig(out, dpi=150); plt.close(fig)
        return out
    return cs


if __name__ == "__main__":
    cases = sys.argv[1:]
    FIG.mkdir(parents=True, exist_ok=True)
    fig, axs = plt.subplots(len(cases), 1, figsize=(10, 2.9 * len(cases)))
    axs = np.atleast_1d(axs)
    for c, ax in zip(cases, axs):
        cs = plot(c, ax)
    fig.colorbar(cs, ax=list(axs), fraction=0.02, label="mode 1 out-of-plane UZ (normalised)")
    out = FIG / "mode1_comparison.png"
    fig.savefig(out, dpi=140, bbox_inches="tight")
    print(out)
