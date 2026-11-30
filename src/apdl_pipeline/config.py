from dataclasses import dataclass
from typing import Optional

@dataclass
class WebModelConfig:
    l_web: float = 200.0
    h_web: float = 70.0
    thick: float = 1.5
    mat_ex: float = 72000.0
    mat_nuxy: float = 0.33
    mat_dens: float = 2.78e-9
    mat_yield: float = 345.0
    load_val: float = 94.51  # Frozen calibrated load with flanges ON (90% of 230 MPa on D=45)  # Frozen calibrated load (Stage H: 90% of 230 MPa)

    # Cutout parameters:
    # cut_shp: 0 = solid (none), 1 = circle, 2 = ellipse
    cut_shp: int = 0
    cut_x: float = 100.0
    cut_d: float = 0.0
    cut_w: float = 0.0
    cut_h: float = 0.0

    # Flange variant (default True: flanges ON)
    flanges: bool = True
    h_flange: float = 4.0
    thick_flange: float = 3.0

    # Mesh sizing
    esize_glb: float = 2.0
    esize_cut: Optional[float] = None

    def get_cutout_esize(self) -> float:
        """Tie cutout mesh size to minimum end curvature radius."""
        if self.esize_cut is not None:
            return self.esize_cut
        if self.cut_shp == 1:
            # Circle: radius is D/2, scale with D/30
            return max(0.5, min(1.5, self.cut_d / 30.0))
        elif self.cut_shp == 2:
            # Ellipse: semi-axes a = W/2, b = H/2
            # Min radius of curvature: rho_min = b^2 / a = H^2 / (2*W)
            a_axis = self.cut_w / 2.0
            b_axis = self.cut_h / 2.0
            rho_min = (b_axis ** 2) / a_axis if a_axis > 0 else 1.0
            # Tie mesh size to rho_min / 3.0
            return max(0.25, min(1.0, rho_min / 3.0))
        return 2.0

def is_valid_geometry(cfg: WebModelConfig) -> tuple[bool, str]:
    """Validate whether geometric parameters form a physically realizable web cutout."""
    if cfg.cut_shp == 1:
        if cfg.cut_d >= cfg.h_web or cfg.cut_d >= cfg.l_web:
            return False, f"Cutout diameter D={cfg.cut_d:.1f} >= web bounds ({cfg.l_web}x{cfg.h_web})"
        if (cfg.cut_x - cfg.cut_d/2.0) <= 0 or (cfg.cut_x + cfg.cut_d/2.0) >= cfg.l_web:
            return False, f"Cutout extends beyond web length [0, {cfg.l_web}]"
        if (cfg.h_web/2.0 - cfg.cut_d/2.0) <= 0 or (cfg.h_web/2.0 + cfg.cut_d/2.0) >= cfg.h_web:
            return False, f"Cutout extends beyond web height [0, {cfg.h_web}]"
    elif cfg.cut_shp == 2:
        if cfg.cut_h >= cfg.h_web or cfg.cut_w >= cfg.l_web:
            return False, f"Cutout dimensions W={cfg.cut_w:.1f}, H={cfg.cut_h:.1f} >= web bounds"
        if (cfg.cut_x - cfg.cut_w/2.0) <= 0 or (cfg.cut_x + cfg.cut_w/2.0) >= cfg.l_web:
            return False, f"Cutout extends beyond web length [0, {cfg.l_web}]"
        if (cfg.h_web/2.0 - cfg.cut_h/2.0) <= 0 or (cfg.h_web/2.0 + cfg.cut_h/2.0) >= cfg.h_web:
            return False, f"Cutout extends beyond web height [0, {cfg.h_web}]"
    return True, "Valid"

def generate_web_apdl(cfg: WebModelConfig, title: str = "WEB STUDY") -> str:
    """Generate APDL input string for 2D plane stress web with dual stress metrics."""
    y_center = cfg.h_web / 2.0
    cut_esize = cfg.get_cutout_esize()

    if not cfg.flanges:
        # Standard web (uniform thickness)
        if cfg.cut_shp == 1:
            # Circle
            cutout_geo = f"""CYL4,{cfg.cut_x:.4f},{y_center:.4f},{cfg.cut_d/2.0:.4f}
ASBA,1,2,,DELETE,DELETE
LOCAL,11,1,{cfg.cut_x:.4f},{y_center:.4f},0
CSYS,11
LSEL,S,LOC,X,{cfg.cut_d/2.0 - 0.01:.4f},{cfg.cut_d/2.0 + 0.01:.4f}
CM,HOLE_LINES,LINE
CSYS,0
LESIZE,HOLE_LINES,{cut_esize:.4f}"""
            cut_area_expr = f"PI_VAL*({cfg.cut_d/2.0:.4f})*({cfg.cut_d/2.0:.4f})"
            has_hole = True
        elif cfg.cut_shp == 2:
            # Analytical Ellipse via scaled unit cylinder moved to center
            a_axis = cfg.cut_w / 2.0
            b_axis = cfg.cut_h / 2.0
            max_axis = max(a_axis, b_axis)
            cutout_geo = f"""CYL4,0,0,1.0
ARSCALE,2,,,{a_axis:.4f},{b_axis:.4f},1.0,,,0
ADELE,2,,,1
AGEN,2,3,,,{cfg.cut_x:.4f},{y_center:.4f},0,,,1
ASBA,1,3,,DELETE,DELETE

LOCAL,11,1,{cfg.cut_x:.4f},{y_center:.4f},0
CSYS,11
LSEL,S,LOC,X,0.01,{max_axis + 0.1:.4f}
CM,HOLE_LINES,LINE
CSYS,0
LESIZE,HOLE_LINES,{cut_esize:.4f}"""
            cut_area_expr = f"PI_VAL*({a_axis:.4f})*({b_axis:.4f})"
            has_hole = True
        else:
            # Solid baseline
            cutout_geo = "! Solid baseline (no cutout)"
            cut_area_expr = "0.0"
            has_hole = False

        prep_geo_mesh = f"""RECTNG,0,L_WEB,0,H_WEB
{cutout_geo}
ESIZE,ESIZE_GLB
ALLSEL
AMESH,ALL"""

        load_pres_expr = "LOAD_VAL/THICK"
        mass_calc_apdl = f"""PI_VAL      = 3.141592653589793
AREA_CUT    = {cut_area_expr}
AREA_TRUE   = (L_WEB*H_WEB)-AREA_CUT
MASS_TONNE  = AREA_TRUE*THICK*MAT_DENS
MASS_KG     = MASS_TONNE*1000.0"""

    else:
        # Flange variant (top & bottom 4mm strips, 3mm thick, web 1.5mm thick)
        flange_h = cfg.h_flange
        flange_t = cfg.thick_flange
        if cfg.cut_shp == 1:
            # Circle
            cutout_geo = f"""CYL4,{cfg.cut_x:.4f},{y_center:.4f},{cfg.cut_d/2.0:.4f}
ASBA,2,4,,DELETE,DELETE
AGLUE,ALL

ASEL,S,LOC,Y,0,{flange_h:.4f}
ASEL,A,LOC,Y,{cfg.h_web - flange_h:.4f},{cfg.h_web:.4f}
AATT,1,2,1,0

ASEL,S,LOC,Y,{flange_h:.4f},{cfg.h_web - flange_h:.4f}
AATT,1,1,1,0

LOCAL,11,1,{cfg.cut_x:.4f},{y_center:.4f},0
CSYS,11
LSEL,S,LOC,X,{cfg.cut_d/2.0 - 0.01:.4f},{cfg.cut_d/2.0 + 0.01:.4f}
CM,HOLE_LINES,LINE
CSYS,0
LESIZE,HOLE_LINES,{cut_esize:.4f}"""
            cut_area_expr = f"PI_VAL*({cfg.cut_d/2.0:.4f})*({cfg.cut_d/2.0:.4f})"
            has_hole = True
        elif cfg.cut_shp == 2:
            # Ellipse
            a_axis = cfg.cut_w / 2.0
            b_axis = cfg.cut_h / 2.0
            max_axis = max(a_axis, b_axis)
            cutout_geo = f"""CYL4,0,0,1.0
ARSCALE,4,,,{a_axis:.4f},{b_axis:.4f},1.0,,,0
ADELE,4,,,1
AGEN,2,5,,,{cfg.cut_x:.4f},{y_center:.4f},0,,,1
ASBA,2,5,,DELETE,DELETE
AGLUE,ALL

ASEL,S,LOC,Y,0,{flange_h:.4f}
ASEL,A,LOC,Y,{cfg.h_web - flange_h:.4f},{cfg.h_web:.4f}
AATT,1,2,1,0

ASEL,S,LOC,Y,{flange_h:.4f},{cfg.h_web - flange_h:.4f}
AATT,1,1,1,0

LOCAL,11,1,{cfg.cut_x:.4f},{y_center:.4f},0
CSYS,11
LSEL,S,LOC,X,0.01,{max_axis + 0.1:.4f}
CM,HOLE_LINES,LINE
CSYS,0
LESIZE,HOLE_LINES,{cut_esize:.4f}"""
            cut_area_expr = f"PI_VAL*({a_axis:.4f})*({b_axis:.4f})"
            has_hole = True
        else:
            # Solid baseline with flanges
            cutout_geo = f"""AGLUE,ALL
ASEL,S,LOC,Y,0,{flange_h:.4f}
ASEL,A,LOC,Y,{cfg.h_web - flange_h:.4f},{cfg.h_web:.4f}
AATT,1,2,1,0

ASEL,S,LOC,Y,{flange_h:.4f},{cfg.h_web - flange_h:.4f}
AATT,1,1,1,0"""
            cut_area_expr = "0.0"
            has_hole = False

        prep_geo_mesh = f"""RECTNG,0,L_WEB,0,{flange_h:.4f}
RECTNG,0,L_WEB,{flange_h:.4f},{cfg.h_web - flange_h:.4f}
RECTNG,0,L_WEB,{cfg.h_web - flange_h:.4f},{cfg.h_web:.4f}
{cutout_geo}
ESIZE,ESIZE_GLB
ALLSEL
AMESH,ALL"""

        load_pres_expr = f"LOAD_VAL/{flange_t:.4f}"
        mass_calc_apdl = f"""PI_VAL      = 3.141592653589793
AREA_CUT    = {cut_area_expr}
VOL_FLANGE  = 2.0*L_WEB*{flange_h:.4f}*{flange_t:.4f}
AREA_WEB    = (L_WEB*(H_WEB-(2.0*{flange_h:.4f})))-AREA_CUT
VOL_WEB     = AREA_WEB*THICK
MASS_TONNE  = (VOL_FLANGE+VOL_WEB)*MAT_DENS
MASS_KG     = MASS_TONNE*1000.0"""

    if has_hole:
        stress_extraction = f"""! 1. Boundary stress (on cutout boundary)
CMSEL,S,HOLE_LINES
NSLL,S,1
NSORT,S,EQV
*GET,S_VM_CUT_MAX,SORT,0,MAX
*GET,S_NODE_CUT_MAX,SORT,0,IMAX
*GET,S_NODE_CUT_X,NODE,S_NODE_CUT_MAX,LOC,X
*GET,S_NODE_CUT_Y,NODE,S_NODE_CUT_MAX,LOC,Y

! 2. Constraint metric: 30 < x < 170 plus cutout boundary
NSEL,S,LOC,X,30.001,{cfg.l_web - 30.001:.4f}
CMSEL,A,HOLE_LINES
NSLL,A,1
NSORT,S,EQV
*GET,CONSTRAINT_METRIC,SORT,0,MAX
*GET,C_NODE_MAX,SORT,0,IMAX
*GET,C_NODE_X,NODE,C_NODE_MAX,LOC,X
*GET,C_NODE_Y,NODE,C_NODE_MAX,LOC,Y"""
    else:
        stress_extraction = f"""! Baseline solid web
NSEL,S,LOC,X,30.001,{cfg.l_web - 30.001:.4f}
NSORT,S,EQV
*GET,S_VM_CUT_MAX,SORT,0,MAX
*GET,S_NODE_CUT_MAX,SORT,0,IMAX
*GET,S_NODE_CUT_X,NODE,S_NODE_CUT_MAX,LOC,X
*GET,S_NODE_CUT_Y,NODE,S_NODE_CUT_MAX,LOC,Y
CONSTRAINT_METRIC=S_VM_CUT_MAX
C_NODE_MAX=S_NODE_CUT_MAX
C_NODE_X=S_NODE_CUT_X
C_NODE_Y=S_NODE_CUT_Y"""

    apdl = f"""/BATCH
/COM, ========================================================
/COM, {title}
/COM, ========================================================

! ============================================================
! ONE CONFIGURATION BLOCK
! ============================================================
L_WEB       = {cfg.l_web:.4f}
H_WEB       = {cfg.h_web:.4f}
THICK       = {cfg.thick:.4f}

MAT_EX      = {cfg.mat_ex:.4f}
MAT_NUXY    = {cfg.mat_nuxy:.4f}
MAT_DENS    = {cfg.mat_dens:.4E}
MAT_YIELD   = {cfg.mat_yield:.4f}

LOAD_VAL    = {cfg.load_val:.4f}

CUT_SHP     = {cfg.cut_shp}
CUT_X       = {cfg.cut_x:.4f}
CUT_D       = {cfg.cut_d:.4f}
CUT_W       = {cfg.cut_w:.4f}
CUT_H       = {cfg.cut_h:.4f}

ESIZE_GLB   = {cfg.esize_glb:.4f}
ESIZE_CUT   = {cut_esize:.4f}
! ============================================================

! Geometric bounds validation
*IF,CUT_SHP,EQ,1,THEN
  *IF,CUT_D,GE,H_WEB,THEN
    /COM, *** ERROR ***: CUTOUT DIAMETER EXCEEDS WEB HEIGHT (IMPOSSIBLE GEOMETRY)
    /EXIT,ALL
  *ENDIF
*ENDIF
*IF,CUT_SHP,EQ,2,THEN
  *IF,CUT_H,GE,H_WEB,THEN
    /COM, *** ERROR ***: CUTOUT HEIGHT EXCEEDS WEB HEIGHT (IMPOSSIBLE GEOMETRY)
    /EXIT,ALL
  *ENDIF
*ENDIF

/PREP7
ET,1,PLANE183
KEYOPT,1,3,3
R,1,THICK
R,2,{cfg.thick_flange:.4f}

MP,EX,1,MAT_EX
MP,PRXY,1,MAT_NUXY
MP,DENS,1,MAT_DENS

{prep_geo_mesh}

! Clamped vertical edges
LSEL,S,LOC,X,0
DL,ALL,,ALL,0
LSEL,S,LOC,X,L_WEB
DL,ALL,,ALL,0

! Top edge uniform line load
LSEL,S,LOC,Y,H_WEB
SFL,ALL,PRES,{load_pres_expr}

ALLSEL
FINISH

/SOLU
ANTYPE,STATIC
OUTRES,ALL,ALL
SOLVE
FINISH

/POST1
SET,LAST

! Max displacement
ALLSEL
NSORT,U,SUM
*GET,U_MAX,SORT,0,MAX
*GET,U_NODE_MAX,SORT,0,IMAX

! Stress extractions
{stress_extraction}

! Mass calculation
{mass_calc_apdl}

! Mesh element volume sum
ALLSEL
ETABLE,EVOL,VOLU
SSUM
*GET,V_ELEM_SUM,SSUM,,ITEM,EVOL
MASS_ELEM_KG = V_ELEM_SUM*MAT_DENS*1000.0

ALLSEL
*GET,NUM_ELEM,ELEM,0,COUNT
*GET,NUM_NODE,NODE,0,COUNT

/COM, --- EXTRACTED RESULTS ---
/COM, Element count:      %NUM_ELEM%
/COM, Node count:         %NUM_NODE%
/COM, Max Disp (mm):      %U_MAX% at node %U_NODE_MAX%
/COM, Boundary SVM (MPa): %S_VM_CUT_MAX% at node %S_NODE_CUT_MAX%
/COM, Constraint Metric:  %CONSTRAINT_METRIC% at node %C_NODE_MAX%
/COM, Mass (kg):          %MASS_KG%
/COM, Mass Mesh (kg):     %MASS_ELEM_KG%

*CFOPEN,results,txt
*VWRITE,S_VM_CUT_MAX
('boundary_stress ',F16.6)
*VWRITE,S_NODE_CUT_MAX
('boundary_node ',F16.0)
*VWRITE,S_NODE_CUT_X
('boundary_node_x ',F16.6)
*VWRITE,S_NODE_CUT_Y
('boundary_node_y ',F16.6)
*VWRITE,CONSTRAINT_METRIC
('constraint_metric ',F16.6)
*VWRITE,C_NODE_MAX
('constraint_node ',F16.0)
*VWRITE,C_NODE_X
('constraint_node_x ',F16.6)
*VWRITE,C_NODE_Y
('constraint_node_y ',F16.6)
*VWRITE,U_MAX
('displacement ',F16.6)
*VWRITE,MASS_KG
('mass ',F16.6)
*VWRITE,MASS_ELEM_KG
('mass_mesh ',F16.6)
*CFCLOS

FINISH
/EXIT,ALL
"""
    return apdl
