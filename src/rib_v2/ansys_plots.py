"""ANSYS result plots for the worked example: rectangular wing, 30% span, limit load, hinged edges, t = 1.016 mm.

Re-solves the optimised rib (2 holes, d/h = 0.5) and its solid baseline on a 3 mm mesh and lets ANSYS draw
its own PNG plots (mesh, supports and loads, von Mises stress, deflection, buckling mode 1).
    uv run rib-ansys-plots            (about 1 min; writes docs/presentation/ansys/)
"""
import shutil, sys
from dataclasses import replace
from pathlib import Path
from apdl_pipeline.paths import REPO_ROOT, RUN_ROOT
from apdl_pipeline.runner import run_ansys_batch
from rib_v2.apdl_shell import BCSpec, CaseSpec, MeshSpec, generate
from rib_v2.dataset import make_rib
from rib_v2.geometry import hole_layout
from rib_v2.loads import load_set

CH = 1472.7272727272727; AIR, CR = 556.5233397883513, 1531.6611813870136
P = AIR + CR; PHI = CR / P; FWH = 0.09434602322227238; T = 1.016
SETUP = """/SHOW,PNG
/GFILE,1400
/RGB,INDEX,100,100,100,0
/RGB,INDEX,0,0,0,15
/PLOPTS,DATE,0
/PLOPTS,WP,0
/TRIAD,OFF
/VIEW,1,0,0,1
/ANG,1
/AUTO,1
"""
def ins(a, anchor, txt, nth=1):
    i = -1
    for _ in range(nth): i = a.index(anchor, i + 1)
    i += len(anchor); return a[:i] + "\n" + txt + "\n" + a[i:]

NAMES = {"optimised": ["01_mesh", "02_mesh_around_hole", "03_supports_and_loads", "04_formed_rib_3d", "05_von_mises_optimised",
                       "06_deflection_optimised", "07_buckling_mode_optimised", "08_buckling_mode_optimised_3d"],
         "baseline": [None, None, None, "09_von_mises_baseline", "10_deflection_baseline", "11_buckling_mode_baseline",
                      "12_buckling_mode_baseline_3d"]}


def main(out=REPO_ROOT / "docs" / "presentation" / "ansys"):
  out = Path(out); out.mkdir(parents=True, exist_ok=True)
  for tag, n in (("optimised", 2), ("baseline", 0)):
      ref, h = make_rib(CH, FWH)
      holes = hole_layout(ref.rib, n, 0.5) if n else []
      up = ref.rib.upper_share
      ls = replace(load_set(ref, "LC3", "limit"), P_air_top=up * AIR, P_air_bot=(1 - up) * AIR, W_crush=CR)
      a = generate(ref, CaseSpec(t_web=T, holes=holes, loads=ls, mesh=MeshSpec(esize=3.0 * CH / 1500),
                   bc=BCSpec(cap_rotx=False, load_line="web"), n_modes=2), f"rib {tag}")
      pre = SETUP + f"/TITLE,Mesh ({tag}): SHELL181, 3 mm global size\nEPLOT\n"
      if n:
          hx, hy, r = holes[0].xc, holes[0].yc, holes[0].d / 2
          pre += f"/FOCUS,1,{hx},{hy},0\n/DIST,1,{1.6*r}\n/TITLE,Mesh refinement around hole 1\nEPLOT\n/AUTO,1\n"
      pre += ("/TITLE,Supports and loads (limit load, hinged edges)\n/PBC,U,,1\n/PBC,ROT,,1\n/PBC,F,,1\n/PSYMB,DOT,1\n"
              "NPLOT\n/PBC,ALL,,0\n/VIEW,1,0.35,0.45,1\n/TITLE,Formed rib with flanges (3D view)\n/ESHAPE,1\nEPLOT\n/ESHAPE,0\n/VIEW,1,0,0,1\n/ANG,1\n/AUTO,1\n")
      a = ins(a, "D,NUX,UX,0", "")
      a = a.replace("ALLSEL\nFINISH\n\n! ---- static", "ALLSEL\n" + pre + "FINISH\n\n! ---- static", 1)
      a = ins(a, "SET,LAST\nALLSEL", "/TITLE,Von Mises stress, top surface, limit load (MPa)\nSHELL,TOP\nPLNSOL,S,EQV\n"
              "/TITLE,Total deflection, limit load (mm)\nPLNSOL,U,SUM\nALLSEL")
      a = ins(a, "SET,1,1\nALLSEL", "/TITLE,Buckling mode 1, out-of-plane shape (normalised)\nPLNSOL,U,Z\n"
              "/VIEW,1,0.2,0.9,0.7\n/AUTO,1\n/TITLE,Buckling mode 1 (3D view, exaggerated 40x)\n/DSCALE,1,40\nPLNSOL,U,Z\n/VIEW,1,0,0,1\n/ANG,1\nALLSEL")
      wd = RUN_ROOT / "ansys_plots" / tag; shutil.rmtree(wd, ignore_errors=True)
      r = run_ansys_batch(a, wd, jobname="rib", timeout_sec=600)
      q = r.results
      print(tag, r.success, r.error_message, "lam1", q.get("lambda_1"), "svm_hole", q.get("svm_max_hole"), "svm_web", q.get("svm_max_web"), "u_max", q.get("u_max"), "mass", q.get("mass_kg"))
      for f, nm in zip(sorted(wd.glob("*.png")), NAMES[tag]):
            if nm: shutil.copy(f, out / f"{nm}.png"); print("  ", nm)


if __name__ == "__main__":
    main(*sys.argv[1:])
