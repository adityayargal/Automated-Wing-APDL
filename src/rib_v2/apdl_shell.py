"""APDL generator for the formed inter-spar rib (model M-S): SHELL181, static + eigenvalue buckling.

Topology (fixed numbering in a fresh session):
  keypoints  top edge z=0: 1-6, z=fw/2: 11-16, z=fw: 21-26 ; bottom: 31-36, 41-46, 51-56
  lines      1 top0, 2 top_rivet, 3 top15, 4 bot0, 5 bot_rivet, 6 bot15   (6-point B-splines)
             7/8 web verticals x=0/L, 9/10 end-flange rivet lines, 11/12 end-flange free edges,
             13-20 short connectors in Z
  areas      1 web (holes subtracted later), 2-3 top flange, 4-5 bottom flange, 6-7 front end flange,
             8-9 rear end flange
Flanges point in +Z (one-sided formed rib), sharp bends.
"""
from dataclasses import dataclass, field
from typing import List

from rib_v2.geometry import Hole, contour_length, rib_edge
from rib_v2.loads import LoadSet
from rib_v2.reference import Reference


@dataclass
class MeshSpec:
    esize: float = 3.0           # global element size, mm
    hole_div_per_circ: int = 64  # elements around each hole
    elem: str = "SHELL181"


@dataclass
class BCSpec:
    spar_clamped: bool = False   # also fix rotations on end-flange rivet lines
    cap_uz: bool = True          # skin restrains cap rivet lines spanwise (UZ = 0)
    cap_rotx: bool = True        # continuous skin over equal bays: zero spanwise slope at the rib (ROTX = 0)
    load_line: str = "rivet"     # where cap loads and cap restraints act: "rivet" (flange centre line, eccentric)
                                 # or "web" (web edge line, load in the web plane: classical plate-edge supports)


@dataclass
class CaseSpec:
    t_web: float
    holes: List[Hole]
    loads: LoadSet
    mesh: MeshSpec = field(default_factory=MeshSpec)
    bc: BCSpec = field(default_factory=BCSpec)
    n_modes: int = 6


def _kp_block(ref: Reference, start: int, top: bool, z: float, npts: int = 6) -> str:
    L = ref.rib.length
    out = []
    for i in range(npts):
        x = L * i / (npts - 1)
        y = rib_edge(x, ref.rib)[0 if top else 1]
        out.append(f"K,{start + i},{x:.6f},{y:.6f},{z:.6f}")
    return "\n".join(out)


def generate(ref: Reference, case: CaseSpec, title: str = "RIB V2") -> str:
    r, m = ref.rib, ref.material
    L, fw = r.length, r.flange_w
    zr = fw / 2.0
    ndiv_top = max(4, round(contour_length(r, True) / case.mesh.esize))
    ndiv_bot = max(4, round(contour_length(r, False) / case.mesh.esize))
    ld = case.loads
    y_front_mid = 0.5 * sum(rib_edge(0.0, r))

    holes_apdl = []
    for i, h in enumerate(case.holes):
        holes_apdl.append(f"CYL4,{h.xc:.6f},{h.yc:.6f},{h.d / 2:.6f}")
    hole_sub = ""
    hole_size = ""
    if case.holes:
        n = len(case.holes)
        hole_sub = (
            "\n".join(holes_apdl)
            + f"\nASEL,S,AREA,,10,{9 + n}\nCM,HOLES,AREA\nALLSEL\nASBA,1,HOLES\nALLSEL\n"
        )
        sel = []
        for i, h in enumerate(case.holes):
            rr = h.d / 2
            sel.append(
                f"LOCAL,{11 + i},1,{h.xc:.6f},{h.yc:.6f},0\nCSYS,{11 + i}\n"
                f"LSEL,{'S' if i == 0 else 'A'},LOC,X,{rr - 0.01:.6f},{rr + 0.01:.6f}\nCSYS,0"
            )
        hole_size = "\n".join(sel) + "\nLSEL,R,LOC,Z,-0.01,0.01\nCM,HOLE_LINES,LINE\n" \
            f"*GET,NHL,LINE,0,COUNT\nLESIZE,HOLE_LINES,,,{max(4, case.mesh.hole_div_per_circ // 4)}\nALLSEL\n"

    clamp = "D,ALL,ROTX,0\nD,ALL,ROTY,0\nD,ALL,ROTZ,0\n" if case.bc.spar_clamped else ""
    cap_dofs = (["UZ"] if case.bc.cap_uz else []) + (["ROTX"] if case.bc.cap_rotx else [])
    top_line, bot_line = {"rivet": (2, 5), "web": (1, 4)}[case.bc.load_line]
    cap_uz = (f"LSEL,S,LINE,,{top_line}\nLSEL,A,LINE,,{bot_line}\nNSLL,S,1\n" + "".join(f"D,ALL,{d},0\n" for d in cap_dofs)
              + "ALLSEL\n") if cap_dofs else ""
    has_holes = 1 if case.holes else 0
    lam_writes = "".join(
        f"LAMV = LAM({i})\n*VWRITE,LAMV\n('lambda_{i} ',E20.10)\n" for i in range(1, case.n_modes + 1)
    )

    # chordwise shape g(x) = cl_a(2/pi)sqrt((1-xi)/xi) + cl_c(8/pi)sqrt(xi(1-xi)), xi = x_front + x/c
    return f"""/BATCH
/COM, {title}
/NERR,200,10000
L_IS   = {L:.6f}
CHORD  = {r.chord:.6f}
XI0    = {r.x_front:.6f}
CLA    = {ld.cl_a:.8f}
CLC    = {ld.cl_c:.8f}
PTOP   = {ld.P_air_top:.6f}
PBOT   = {ld.P_air_bot:.6f}
WCR    = {ld.W_crush:.6f}
TWEB   = {case.t_web:.6f}
PI_V   = 3.14159265358979

/PREP7
ET,1,{case.mesh.elem}
KEYOPT,1,3,2
KEYOPT,1,8,2
SECTYPE,1,SHELL
SECDATA,TWEB,1,0.0,3
MP,EX,1,{m.E}
MP,PRXY,1,{m.nu}
MP,DENS,1,{m.rho:.6E}

{_kp_block(ref, 1, True, 0.0)}
{_kp_block(ref, 11, True, zr)}
{_kp_block(ref, 21, True, fw)}
{_kp_block(ref, 31, False, 0.0)}
{_kp_block(ref, 41, False, zr)}
{_kp_block(ref, 51, False, fw)}

BSPLIN,1,2,3,4,5,6
BSPLIN,11,12,13,14,15,16
BSPLIN,21,22,23,24,25,26
BSPLIN,31,32,33,34,35,36
BSPLIN,41,42,43,44,45,46
BSPLIN,51,52,53,54,55,56
L,31,1
L,36,6
L,41,11
L,46,16
L,51,21
L,56,26
L,1,11
L,11,21
L,31,41
L,41,51
L,6,16
L,16,26
L,36,46
L,46,56

AL,1,8,4,7
AL,1,17,2,13
AL,2,18,3,14
AL,4,19,5,15
AL,5,20,6,16
AL,7,13,9,15
AL,9,14,11,16
AL,8,17,10,19
AL,10,18,12,20
*GET,NAREA0,AREA,0,COUNT

{hole_sub}
! ---- mesh controls
LESIZE,1,,,{ndiv_top}
LESIZE,2,,,{ndiv_top}
LESIZE,3,,,{ndiv_top}
LESIZE,4,,,{ndiv_bot}
LESIZE,5,,,{ndiv_bot}
LESIZE,6,,,{ndiv_bot}
LESIZE,13,,,3
LESIZE,14,,,3
LESIZE,15,,,3
LESIZE,16,,,3
LESIZE,17,,,3
LESIZE,18,,,3
LESIZE,19,,,3
LESIZE,20,,,3
{hole_size}
ESIZE,{case.mesh.esize}
TYPE,1
SECNUM,1
MAT,1
MSHAPE,0,2D
ASEL,S,AREA,,2,9
MSHKEY,1
AMESH,ALL
ALLSEL
MSHKEY,0
AMESH,ALL
ALLSEL
NUMMRG,NODE
*GET,NELEM,ELEM,0,COUNT
*GET,NNODE,NODE,0,COUNT

! ---- boundary conditions
LSEL,S,LINE,,9
LSEL,A,LINE,,10
NSLL,S,1
D,ALL,UY,0
D,ALL,UZ,0
{clamp}ALLSEL
{cap_uz}NUX = NODE(0,{y_front_mid:.6f},{zr:.6f})
D,NUX,UX,0

! ---- loads on cap rivet lines: air (shape-distributed, up) + crushing (uniform, inward)
! end nodes sit on the restrained spar lines: their share is redistributed to interior nodes
FAPPL = 0
*DO,LN,1,2
  *IF,LN,EQ,1,THEN
    LSEL,S,LINE,,{top_line}
    PAIR = PTOP
    SGNC = -1
  *ELSE
    LSEL,S,LINE,,{bot_line}
    PAIR = PBOT
    SGNC = 1
  *ENDIF
  NSLL,S,1
  *GET,NN,NODE,0,COUNT
  DXN = L_IS/(NN-1)
  ! pass 1: integrals of shape and of tributary length
  SG = 0
  ST = 0
  ND = 0
  *DO,I,1,NN
    ND = NDNEXT(ND)
    XN = NX(ND)
    TR = DXN
    *IF,XN,LT,0.01,THEN
      TR = 0
    *ENDIF
    *IF,XN,GT,L_IS-0.01,THEN
      TR = 0
    *ENDIF
    XI = XI0 + XN/CHORD
    GX = CLA*(2/PI_V)*SQRT((1-XI)/XI) + CLC*(8/PI_V)*SQRT(XI*(1-XI))
    SG = SG + GX*TR
    ST = ST + TR
  *ENDDO
  ! pass 2: apply
  ND = 0
  *DO,I,1,NN
    ND = NDNEXT(ND)
    XN = NX(ND)
    TR = DXN
    *IF,XN,LT,0.01,THEN
      TR = 0
    *ENDIF
    *IF,XN,GT,L_IS-0.01,THEN
      TR = 0
    *ENDIF
    XI = XI0 + XN/CHORD
    GX = CLA*(2/PI_V)*SQRT((1-XI)/XI) + CLC*(8/PI_V)*SQRT(XI*(1-XI))
    FYN = PAIR*GX*TR/SG + SGNC*WCR*TR/ST
    F,ND,FY,FYN
    FAPPL = FAPPL + FYN
  *ENDDO
*ENDDO
ALLSEL
FINISH

! ---- static
/SOLU
ANTYPE,STATIC
PSTRES,ON
SOLVE
FINISH

/POST1
SET,LAST
ALLSEL
NSORT,U,SUM
*GET,UMAX,SORT,0,MAX
*GET,UMN,SORT,0,IMAX
UMX = NX(UMN)
UMY = NY(UMN)
UMZ = NZ(UMN)
NSORT,U,Z,0,1
*GET,UZMAX,SORT,0,MAX
NSORT,U,Y,0,1
*GET,UYMAX,SORT,0,MAX
SHELL,TOP
NSORT,S,EQV
*GET,SVT,SORT,0,MAX
SHELL,BOT
NSORT,S,EQV
*GET,SVB,SORT,0,MAX
SVMAX = SVT
*IF,SVB,GT,SVMAX,THEN
  SVMAX = SVB
*ENDIF
! web away from the restrained spar lines (excludes 2 element rows)
NSEL,S,LOC,Z,-0.01,0.01
NSEL,R,LOC,X,{2 * case.mesh.esize:.4f},{L - 2 * case.mesh.esize:.4f}
SHELL,TOP
NSORT,S,EQV
*GET,SWT,SORT,0,MAX
SHELL,BOT
NSORT,S,EQV
*GET,SWB,SORT,0,MAX
SVWEB = SWT
*IF,SWB,GT,SVWEB,THEN
  SVWEB = SWB
*ENDIF
SHELL,MID
NSORT,S,XY,0,1
*GET,TAUWEB,SORT,0,MAX
ALLSEL
SVHOLE = 0
*IF,{has_holes},EQ,1,THEN
  CMSEL,S,HOLE_LINES
  NSLL,S,1
  SHELL,TOP
  NSORT,S,EQV
  *GET,SHT,SORT,0,MAX
  SHELL,BOT
  NSORT,S,EQV
  *GET,SHB,SORT,0,MAX
  SVHOLE = SHT
  *IF,SHB,GT,SVHOLE,THEN
    SVHOLE = SHB
  *ENDIF
  ALLSEL
*ENDIF
SHELL,TOP
! reactions on spar rivet lines
LSEL,S,LINE,,9
LSEL,A,LINE,,10
NSLL,S,1
*GET,NR,NODE,0,COUNT
RSUM = 0
ND = 0
*DO,I,1,NR
  ND = NDNEXT(ND)
  *GET,RY,NODE,ND,RF,FY
  RSUM = RSUM + RY
*ENDDO
ALLSEL
ETABLE,EVOL,VOLU
SSUM
*GET,VOLS,SSUM,,ITEM,EVOL
MASSKG = VOLS*{m.rho:.6E}*1000.0
FINISH

! ---- eigenvalue buckling
/SOLU
ANTYPE,BUCKLE
BUCOPT,LANB,{case.n_modes},0,1.0E6,RANGE
MXPAND,{case.n_modes}
SOLVE
FINISH
/POST1
*DIM,LAM,ARRAY,{case.n_modes}
*DO,I,1,{case.n_modes}
  SET,1,I
  *GET,LAM(I),ACTIVE,0,SET,FREQ
*ENDDO
SET,1,1
ALLSEL
NSORT,U,SUM
*GET,MNODE,SORT,0,IMAX
MX = NX(MNODE)
MY = NY(MNODE)
MZ = NZ(MNODE)

*CFOPEN,results,txt
*VWRITE,NELEM
('n_elem ',F16.0)
*VWRITE,NNODE
('n_node ',F16.0)
*VWRITE,MASSKG
('mass_kg ',E20.10)
*VWRITE,FAPPL
('f_applied_y ',F20.8)
*VWRITE,RSUM
('reaction_y ',F20.8)
*VWRITE,UMAX
('u_max ',F20.8)
*VWRITE,UMX
('u_max_x ',F16.4)
*VWRITE,UMY
('u_max_y ',F16.4)
*VWRITE,UMZ
('u_max_z ',F16.4)
*VWRITE,UZMAX
('uz_max_abs ',F20.8)
*VWRITE,UYMAX
('uy_max_abs ',F20.8)
*VWRITE,SVMAX
('svm_max_all ',F20.8)
*VWRITE,SVWEB
('svm_max_web ',F20.8)
*VWRITE,SVHOLE
('svm_max_hole ',F20.8)
*VWRITE,TAUWEB
('tau_xy_max_web ',F20.8)
{lam_writes}*VWRITE,MX
('mode1_x ',F16.4)
*VWRITE,MY
('mode1_y ',F16.4)
*VWRITE,MZ
('mode1_z ',F16.4)
*CFCLOS
FINISH
/EXIT,ALL
"""
