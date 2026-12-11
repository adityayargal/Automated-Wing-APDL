"""Mesh study for the dataset mesh: three element sizes, GCI (Roache) on Lam and web stress.
    uv run python -m rib_v2.verify.mesh_check
"""
import json
import math

from apdl_pipeline.paths import REPO_ROOT
from rib_v2.dataset import SUPPORTS, run_jobs

CASES = [dict(n=0, th=0.005, rd=0.0, phi=0.75, fwh=0.094), dict(n=2, th=0.005, rd=0.6, phi=0.75, fwh=0.094),
         dict(n=3, th=0.004, rd=0.5, phi=0.05, fwh=0.10), dict(n=3, th=0.009, rd=0.6, phi=0.85, fwh=0.08)]
SIZES = (4.0, 2.8, 2.0)     # 4 mm is the dataset mesh


def gci(f1, f2, f3, r=math.sqrt(2)):
    """f1 finest. GCI of the COARSE (dataset) grid relative to the Richardson estimate; first-order fallback, Fs = 1.25."""
    e21, e32 = f2 - f1, f3 - f2
    p = math.log(abs(e32 / e21)) / math.log(r) if e21 and e32 / e21 > 1.05 else 1.0
    p = min(max(p, 0.5), 4.0)
    fx = f1 - e21 / (r**p - 1)
    return 1.25 * abs((f3 - fx) / fx) * 100, p


if __name__ == "__main__":
    path = REPO_ROOT / "data" / "v2_surrogate" / "mesh_check.csv"
    jobs = [dict(name=f"mesh{i}_{s}_{es}", group="mesh", support=s, esize=es, **c)
            for i, c in enumerate(CASES) for s in SUPPORTS for es in SIZES]
    R = {r["name"]: r for r in run_jobs(jobs, path, workers=4)}
    out = []
    for i, c in enumerate(CASES):
        for s in SUPPORTS:
            row = dict(case=i, support=s, n=c["n"], rd=c["rd"], phi=c["phi"])
            for q in ("Lam", "Sig", "Del") if c["n"] else ("Lam", "Del"):
                f3, f2, f1 = (R[f"mesh{i}_{s}_{es}"][q] for es in SIZES)
                g, p = gci(f1, f2, f3)
                row |= {f"{q}_diff_4_vs_2mm_pct": round(100 * (f3 / f1 - 1), 2), f"{q}_GCI_4mm_pct": round(g, 2)}
            out.append(row)
            print(row, flush=True)
    (path.with_suffix(".json")).write_text(json.dumps(out, indent=1) + "\n")
