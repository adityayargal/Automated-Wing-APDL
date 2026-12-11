"""Validation against NASA CR-132548 "Shear Buckling of Square Perforated Plates" (Grosskurth, White, Galaher, Thomas, Cornell).

Clamped 10 x 10 x 0.063 in aluminium plate, central circular hole, uniform edge shear deformation. Loads are the
diagonal tension T (lb) of a hinged frame, so T is recovered from the total work (2U = V gamma b), T = V sqrt(2).
Using the shear reaction of one edge instead is wrong for large holes (edges also carry direct stress).
NASA numbers: report text, "experimental versus analytical buckling loads". E = 10.2e6 psi: report, specimen section.
    uv run python -m rib_v2.verify.nasa_cr132548
"""
import json
import math

from apdl_pipeline.paths import REPO_ROOT, RUN_ROOT
from apdl_pipeline.runner import run_ansys_batch

IN, LBF = 25.4, 4.4482216
B, T, NU, G0 = 10 * IN, 0.063 * IN, 0.33, 1e-4
E = 10.2e6 * LBF / IN**2
ANALYSIS = {0.0: 4954, 0.2: 3940, 0.4: 3014, 0.6: 2482}
TEST = {0.0: 5400, 0.2: 4100, 0.4: 2700, 0.6: 2200}


def apdl(db: float, es: float) -> str:
    hole = f"CYL4,0,0,{db * B / 2}\nASBA,1,2\n" if db else ""
    return f"""/BATCH
/PREP7
ET,1,SHELL181
KEYOPT,1,3,2
SECTYPE,1,SHELL
SECDATA,{T}
MP,EX,1,{E}
MP,PRXY,1,{NU}
RECTNG,{-B/2},{B/2},{-B/2},{B/2}
{hole}ESIZE,{es}
MSHKEY,0
AMESH,ALL
NSEL,S,LOC,X,{-B/2}
NSEL,A,LOC,X,{B/2}
NSEL,A,LOC,Y,{-B/2}
NSEL,A,LOC,Y,{B/2}
D,ALL,UZ,0
D,ALL,ROTX,0
D,ALL,ROTY,0
*GET,NN,NODE,0,COUNT
ND=0
*DO,I,1,NN
  ND=NDNEXT(ND)
  D,ND,UX,{G0/2}*NY(ND)
  D,ND,UY,{G0/2}*NX(ND)
*ENDDO
ALLSEL
FINISH
/SOLU
ANTYPE,STATIC
PSTRES,ON
SOLVE
FINISH
/POST1
SET,LAST
ETABLE,SE,SENE
SSUM
*GET,UT,SSUM,,ITEM,SE
FINISH
/SOLU
ANTYPE,BUCKLE
BUCOPT,LANB,2,0,1.0E6,RANGE
SOLVE
FINISH
/POST1
SET,1,1
*GET,L1,ACTIVE,0,SET,FREQ
*CFOPEN,results,txt
*VWRITE,L1
('lambda_1 ',E20.10)
*VWRITE,UT
('energy ',E20.10)
*CFCLOS
FINISH
/EXIT,ALL
"""


def main() -> list[dict]:
    rows = []
    for es in (8.0, 6.0, 4.0):
        for db in ANALYSIS:
            r = run_ansys_batch(apdl(db, es), RUN_ROOT / "verify_nasa" / f"es{es}_db{db}", jobname="nasa")
            if not r.success:
                raise RuntimeError(r.error_message)
            V = 2 * r.results["energy"] / (G0 * B)
            fe = V * r.results["lambda_1"] * math.sqrt(2) / LBF
            rows.append(dict(esize_mm=es, d_over_b=db, T_fe_lb=round(fe, 1), T_nasa_analysis_lb=ANALYSIS[db],
                             T_nasa_test_lb=TEST[db], err_vs_analysis_pct=round(100 * (fe / ANALYSIS[db] - 1), 2),
                             err_vs_test_pct=round(100 * (fe / TEST[db] - 1), 2)))
            print(rows[-1], flush=True)
    (REPO_ROOT / "data" / "v2_surrogate" / "nasa_cr132548.json").write_text(json.dumps(rows, indent=1) + "\n")
    return rows


if __name__ == "__main__":
    main()
