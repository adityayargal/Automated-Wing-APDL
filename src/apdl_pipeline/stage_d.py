from apdl_pipeline.paths import RUN_ROOT, OUT_ROOT, mirror
import sys
from pathlib import Path
from apdl_pipeline.runner import run_ansys_batch

def run_stage_d():
    workdir = (RUN_ROOT / "stage_d")
    workdir.mkdir(parents=True, exist_ok=True)

    apdl = """/BATCH
/COM, ========================================================
/COM, STAGE D: VALIDATION - WIDE PLATE WITH HOLE (TENSION)
/COM, ========================================================

HOLE_D      = 20.0
HOLE_R      = HOLE_D/2.0
PLATE_W     = 120.0
PLATE_L     = 300.0
THICK       = 1.5

MAT_EX      = 72000.0
MAT_NUXY    = 0.33
MAT_DENS    = 2.78E-09

SIGMA_NOM_G = 10.0

X_HALF      = PLATE_L/2.0
Y_HALF      = PLATE_W/2.0

ESIZE_GLB   = 2.0
ESIZE_HOLE  = 0.5

/PREP7
ET,1,PLANE183
KEYOPT,1,3,3
R,1,THICK

MP,EX,1,MAT_EX
MP,PRXY,1,MAT_NUXY
MP,DENS,1,MAT_DENS

RECTNG,0,X_HALF,0,Y_HALF
CYL4,0,0,HOLE_R,0,HOLE_R,90
ASBA,1,2

LOCAL,11,1,0,0,0
CSYS,11
LSEL,S,LOC,X,HOLE_R-0.01,HOLE_R+0.01
CM,HOLE_LINE,LINE
CSYS,0

LESIZE,HOLE_LINE,ESIZE_HOLE
ESIZE,ESIZE_GLB
ALLSEL
AMESH,ALL

LSEL,S,LOC,Y,0
DL,ALL,,UY,0

LSEL,S,LOC,X,0
DL,ALL,,UX,0

LSEL,S,LOC,X,X_HALF
SFL,ALL,PRES,-SIGMA_NOM_G

ALLSEL
FINISH

/SOLU
ANTYPE,STATIC
OUTRES,ALL,ALL
SOLVE
FINISH

/POST1
SET,LAST

CMSEL,S,HOLE_LINE
NSLL,S,1
NSORT,S,X
*GET,SX_PEAK,SORT,0,MAX
*GET,SX_NODE,SORT,0,IMAX

LAMBDA_VAL=HOLE_D/PLATE_W
SIGMA_NOM_N=SIGMA_NOM_G/(1.0-LAMBDA_VAL)

K_TN_PETERSON=3.000-(3.140*LAMBDA_VAL)+(3.667*LAMBDA_VAL*LAMBDA_VAL)-(1.527*LAMBDA_VAL*LAMBDA_VAL*LAMBDA_VAL)
K_TG_PETERSON=K_TN_PETERSON/(1.0-LAMBDA_VAL)
SIGMA_PEAK_THEORY=K_TG_PETERSON*SIGMA_NOM_G

KT_GROSS_FE=SX_PEAK/SIGMA_NOM_G
KT_NET_FE=SX_PEAK/SIGMA_NOM_N
DISCREPANCY_PCT=(ABS(KT_GROSS_FE-K_TG_PETERSON)/K_TG_PETERSON)*100.0

ALLSEL
*GET,NUM_ELEM,ELEM,0,COUNT
*GET,NUM_NODE,NODE,0,COUNT

/COM, --- EXTRACTED RESULTS ---
/COM, Element count: %NUM_ELEM%
/COM, Node count:    %NUM_NODE%
/COM, FE Peak SX:    %SX_PEAK% at node %SX_NODE%
/COM, FE Kt Gross:   %KT_GROSS_FE%
/COM, Peterson Kt:   %K_TG_PETERSON%

*CFOPEN,results,txt
*VWRITE,SX_PEAK
('peak_stress ',F16.6)
*VWRITE,KT_GROSS_FE
('kt_gross ',F16.6)
*VWRITE,KT_NET_FE
('kt_net ',F16.6)
*VWRITE,K_TG_PETERSON
('kt_peterson_gross ',F16.6)
*VWRITE,DISCREPANCY_PCT
('discrepancy_pct ',F16.6)
*CFCLOS

FINISH
/EXIT,ALL
"""
    print("=" * 70)
    print("STAGE D: WIDE PLATE STRESS CONCENTRATION VALIDATION")
    print("=" * 70)
    print("Running ANSYS batch validation...")

    res = run_ansys_batch(apdl, workdir, jobname="validation")
    if not res.success:
        print(f"FAILED: {res.error_message}")
        sys.exit(1)

    peak_sx = res.results.get("peak_stress", 0.0)
    kt_fe = res.results.get("kt_gross", 0.0)
    kt_net = res.results.get("kt_net", 0.0)
    kt_peterson = res.results.get("kt_peterson_gross", 0.0)
    disc = res.results.get("discrepancy_pct", 0.0)

    print("\n" + "=" * 60)
    print("VALIDATION SUMMARY (Finite-Width Plate, D=20 mm, W=120 mm)")
    print("-" * 60)
    print(f"Hole Diameter (d):           20.0 mm")
    print(f"Plate Width (W):             120.0 mm (W/d = 6.0 >= 5)")
    print(f"Nominal Far-field Stress:    10.0 MPa")
    print(f"FE Peak Stress (sigma_x):    {peak_sx:.4f} MPa")
    print(f"FE Gross Kt:                 {kt_fe:.4f} (Expected ~3)")
    print(f"Peterson Finite-Width Kt:    {kt_peterson:.4f}")
    print(f"FE Net Kt:                   {kt_net:.4f}")
    print(f"Discrepancy vs Peterson:     {disc:.3f}%")
    print("=" * 60)

    passed = disc < 5.0 and abs(kt_fe - 3.0) < 0.2
    print(f"Stage D Status: {'PASSED' if passed else 'FAILED'}")
    return res.results

if __name__ == "__main__":
    run_stage_d()
