"""H5: solid rib web under crushing only, FE vs closed-form plate buckling (Timoshenko & Gere; Bruhn C5).

Long rectangular plate (length L between spars, height h) squeezed across h, ends at the spars hinged:
  hinged long edges:   sigma_cr = pi^2 D / (t h^2) (1 + (h/L)^2)^2
  clamped long edges:  sigma_cr = pi^2 D / (t h^2) (4 + 2 (h/L)^2 + 0.75 (h/L)^4), one-term energy solution
The rib is deepest at about 30% chord, so the closed form is evaluated at the mean depth and at the maximum depth.
    uv run python -m rib_v2.verify.hand_crush
"""
import json
import math

from apdl_pipeline.paths import REPO_ROOT
from rib_v2.dataset import make_rib, solve
from rib_v2.geometry import depth


def closed_form_load(support, t, h, L, E, nu=0.33):
    D = E * t**3 / (12 * (1 - nu**2))
    b = (h / L) ** 2
    # w = sin(pi x/L) * sin(pi y/h)            (hinged)
    # w = sin(pi x/L) * (1 - cos(2 pi y/h))    (clamped): energy / work with  int f^2 = 3/2, int f'^2 = 2, int f''^2 = 8
    k = (1 + b) ** 2 if support == "hinged" else 4 + 2 * b + 0.75 * b**2
    return k * math.pi**2 * D / h**2 * L        # total force per cap, N


if __name__ == "__main__":
    out = []
    for s in ("hinged", "clamped"):
        th, fwh = 0.005, 0.094
        ref, h = make_rib(1500.0, fwh)
        L = ref.rib.length
        hmax = max(depth(L * i / 200, ref.rib) for i in range(201))
        r = solve(f"hand_crush_{s}", "hand", s, 0, th, 0.0, 1.0, fwh)
        fe = r["lam1"] * r["P"]
        lo, hi = (closed_form_load(s, r["t"], x, L, r["E"]) for x in (hmax, h))
        out.append(dict(support=s, fe_crushing_load_N=round(fe, 1), closed_form_max_depth_N=round(lo, 1),
                        closed_form_mean_depth_N=round(hi, 1), fe_vs_max_depth_pct=round(100 * (fe / lo - 1), 1),
                        fe_vs_mean_depth_pct=round(100 * (fe / hi - 1), 1)))
        print(out[-1])
    (REPO_ROOT / "data" / "v2_surrogate" / "hand_crush.json").write_text(json.dumps(out, indent=1) + "\n")
