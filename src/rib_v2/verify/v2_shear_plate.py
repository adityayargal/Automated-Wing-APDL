"""V2: simply supported rectangular plate in pure shear, SHELL181 eigenvalue buckling vs closed form.

tau_cr = k pi^2 E / (12 (1 - nu^2)) (t/b)^2,  k = 5.35 + 4 (b/a)^2  (a >= b, all edges SS)
Reference for k: Timoshenko & Gere, Theory of Elastic Stability; Bruhn, Analysis & Design of Flight
Vehicle Structures, sec. C5. The fit is quoted as accurate to within about 2 percent.
"""
import json
import math

from apdl_pipeline.paths import RUN_ROOT
from apdl_pipeline.runner import run_ansys_batch

A, B, T, E, NU, Q = 300.0, 100.0, 1.0, 72400.0, 0.33, 1.0


def closed_form() -> float:
    k = 5.35 + 4 * (B / A) ** 2
    return k * math.pi**2 * E / (12 * (1 - NU**2)) * (T / B) ** 2


def apdl(esize: float, elem: str = "SHELL181") -> str:
    nx, ny = round(A / esize), round(B / esize)
    return f"""/BATCH
/PREP7
ET,1,{elem}
{"KEYOPT,1,3,2" if elem == "SHELL181" else ""}
SECTYPE,1,SHELL
SECDATA,{T}
MP,EX,1,{E}
MP,PRXY,1,{NU}
RECTNG,0,{A},0,{B}
LSEL,S,LOC,Y,0
LSEL,A,LOC,Y,{B}
LESIZE,ALL,,,{nx}
LSEL,S,LOC,X,0
LSEL,A,LOC,X,{A}
LESIZE,ALL,,,{ny}
ALLSEL
MSHKEY,1
AMESH,ALL
NSEL,S,LOC,X,0
NSEL,A,LOC,X,{A}
NSEL,A,LOC,Y,0
NSEL,A,LOC,Y,{B}
D,ALL,UZ,0
ALLSEL
D,NODE(0,0,0),UX,0
D,NODE(0,0,0),UY,0
D,NODE({A},0,0),UY,0
DX = {A / nx}
DY = {B / ny}
! shear flow q on all edges (positive tau_xy)
*DO,E_,1,4
  *IF,E_,EQ,1,THEN
    NSEL,S,LOC,Y,0
  *ELSEIF,E_,EQ,2,THEN
    NSEL,S,LOC,Y,{B}
  *ELSEIF,E_,EQ,3,THEN
    NSEL,S,LOC,X,0
  *ELSE
    NSEL,S,LOC,X,{A}
  *ENDIF
  *GET,NN,NODE,0,COUNT
  ND = 0
  *DO,I,1,NN
    ND = NDNEXT(ND)
    XN = NX(ND)
    YN = NY(ND)
    *IF,E_,LE,2,THEN
      TR = DX
      *IF,XN,LT,0.001,THEN
        TR = DX/2
      *ENDIF
      *IF,XN,GT,{A}-0.001,THEN
        TR = DX/2
      *ENDIF
      *IF,E_,EQ,1,THEN
        F,ND,FX,-{Q}*TR
      *ELSE
        F,ND,FX,{Q}*TR
      *ENDIF
    *ELSE
      TR = DY
      *IF,YN,LT,0.001,THEN
        TR = DY/2
      *ENDIF
      *IF,YN,GT,{B}-0.001,THEN
        TR = DY/2
      *ENDIF
      *IF,E_,EQ,3,THEN
        F,ND,FY,-{Q}*TR
      *ELSE
        F,ND,FY,{Q}*TR
      *ENDIF
    *ENDIF
  *ENDDO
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
SHELL,MID
NSEL,S,LOC,X,{A / 4},{3 * A / 4}
NSEL,R,LOC,Y,{B / 4},{3 * B / 4}
NSORT,S,XY
*GET,TXYMIN,SORT,0,MIN
*GET,TXYMAX,SORT,0,MAX
ALLSEL
FINISH
/SOLU
ANTYPE,BUCKLE
BUCOPT,LANB,4,0,1.0E6,RANGE
MXPAND,4
SOLVE
FINISH
/POST1
SET,1,1
*GET,L1,ACTIVE,0,SET,FREQ
SET,1,2
*GET,L2,ACTIVE,0,SET,FREQ
*CFOPEN,results,txt
*VWRITE,L1
('lambda_1 ',E20.10)
*VWRITE,L2
('lambda_2 ',E20.10)
*VWRITE,TXYMIN
('tau_center_min ',E20.10)
*VWRITE,TXYMAX
('tau_center_max ',E20.10)
*CFCLOS
FINISH
/EXIT,ALL
"""


def main():
    ref = closed_form()
    rows = []
    # SHELL281 needs consistent (1/6, 2/3, 1/6) edge-load lumping for midside nodes: not implemented yet
    for elem in ("SHELL181",):
        for es in (10.0, 5.0, 2.5):
            r = run_ansys_batch(apdl(es, elem), RUN_ROOT / "v2" / "verify_V2" / f"{elem}_es{es}", jobname="v2plate")
            lam = r.results.get("lambda_1", float("nan"))
            tau_fe = lam * Q / T
            rows.append({"elem": elem, "esize": es, "status": r.success, "lambda_1": lam,
                         "tau_cr_fe": tau_fe, "tau_cr_closed": ref, "err_pct": (tau_fe - ref) / ref * 100,
                         "tau_center_min": r.results.get("tau_center_min"), "tau_center_max": r.results.get("tau_center_max")})
            print(rows[-1])
    out = RUN_ROOT / "v2" / "verify_V2" / "summary.json"
    out.write_text(json.dumps(rows, indent=2))
    return rows


if __name__ == "__main__":
    main()
