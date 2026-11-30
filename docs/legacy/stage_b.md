# Stage B: Baseline Solid Web Analysis Report

## 1. Executive Summary
Stage B establishes the baseline FEA solution for the 2D plane stress solid web (without cutout) under fixed-fixed vertical boundary conditions and a uniform top line load of $40\text{ N/mm}$. The mass was verified against the analytical target ($0.0584\text{ kg}$) with an error of only $0.0342\%$, satisfying the Gate B criterion ($<1\%$).

## 2. Solver Environment & Licence
- **Solver**: ANSYS Mechanical APDL 2022 R1 (`ANSYS221.exe`)
- **Host Execution**: Fedora Linux WSL2 issuing Windows batch calls into `C:\ribtest`
- **Licence Type**: **Ansys Mechanical Enterprise**
- **Batch Invocation**:
  ```bash
  cd /mnt/c/ribtest
  "/mnt/c/Program Files/ANSYS Inc/v221/ansys/bin/winx64/ANSYS221.exe" \
    -b \
    -i 'C:\ribtest\baseline.inp' \
    -o 'C:\ribtest\baseline.out' \
    -j baseline \
    -dir 'C:\ribtest' \
    -np 1 < /dev/null
  ```

## 3. Model Configuration & Parameters
All model and numerical parameters are defined exclusively in one configuration block in [baseline.inp](file:///mnt/c/ribtest/baseline.inp):

```ansys
! ============================================================
! CONFIGURATION BLOCK
! ============================================================
L_WEB       = 200.0         ! Web length (mm)
H_WEB       = 70.0          ! Web height (mm)
THICK       = 1.5           ! Web thickness (mm)

MAT_EX      = 72000.0       ! Young's modulus (MPa) [Al 2024-T3]
MAT_NUXY    = 0.33          ! Poisson's ratio
MAT_DENS    = 2.78E-09      ! Density (tonne/mm^3)
MAT_YIELD   = 345.0         ! Yield strength (MPa)

LOAD_VAL    = 40.0          ! Uniform line load on top edge (N/mm)

! Cutout parameters:
CUT_SHP     = 0             ! 0 = solid baseline (no cutout)
CUT_X       = 100.0         ! Cutout center X (mm)
CUT_D       = 0.0           ! Circle diameter (mm)
CUT_W       = 0.0           ! Ellipse width (mm)
CUT_H       = 0.0           ! Ellipse height (mm)

! Meshing parameters:
ESIZE_GLB   = 2.0           ! Global element edge size (mm)
ESIZE_CUT   = 1.0           ! Cutout boundary element size (mm)
! ============================================================
```

## 4. Finite Element Formulation & Mesh Statistics
- **Element Type**: `PLANE183` (8-node quadratic 2D solid element)
- **Behavior**: Plane stress with thickness (`KEYOPT(3)=3`, `R=1.5`)
- **Global Mesh Sizing**: $2.0\text{ mm}$ uniform
- **Total Elements**: `3,500`
- **Total Nodes**: `10,771`

## 5. Boundary Conditions & Loading
- **Left Edge ($x = 0$)**: Fully clamped (`UX = 0`, `UY = 0`).
- **Right Edge ($x = 200\text{ mm}$)**: Fully clamped (`UX = 0`, `UY = 0`).
- **Top Edge ($y = 70\text{ mm}$)**: Uniform downward line load $q = 40\text{ N/mm}$, applied as surface pressure $P = \frac{q}{t} = \frac{40}{1.5} = 26.666667\text{ MPa}$.
- **Reaction Verification**: Total vertical reaction force $\sum F_y = -8000.0\text{ N}$, exactly balancing $q \times L = 40 \times 200 = 8000\text{ N}$.

## 6. Mass Verification
- **Analytical Area**: $A = 200 \times 70 = 14,000\text{ mm}^2$
- **Volume**: $V = 14,000 \times 1.5 = 21,000\text{ mm}^3$
- **Theoretical Mass**: $M = 21,000\text{ mm}^3 \times 2.78 \times 10^{-9}\text{ tonne/mm}^3 \times 1000\text{ kg/tonne} = \mathbf{0.058380\text{ kg}}$
- **Expected Baseline Mass**: $0.058400\text{ kg}$
- **Mismatch**:
  $$\text{Mismatch} = \frac{|0.058380 - 0.058400|}{0.058400} \times 100\% = \mathbf{0.0342\%} \ll 1\%$$
- **Gate Criterion**: PASS.

## 7. Results ([results.txt](file:///mnt/c/ribtest/results.txt))
```text
stress        66.973449
displacement         0.139210
mass         0.058380
```
- **Max von Mises Stress** ($30 < x < 170\text{ mm}$): `66.973449 MPa` (at node 2155, interior region free of fixed-support corner stress singularities).
- **Max Total Displacement**: `0.139210 mm` (at node 372).
- **Mass**: `0.058380 kg`.

## 8. Log Verification
- **Error Log ([baseline.err](file:///mnt/c/ribtest/baseline.err))**:
  ```text
  /COM,ANSYS RELEASE 2022 R1           BUILD 22.1      UP20211129       22:41:50
  ```
  *(Zero errors, zero warnings)*
- **Output Log Tail ([baseline.out](file:///mnt/c/ribtest/baseline.out))**:
  ```text
  +------------------ E N D   A N S Y S   S T A T I S T I C S -------------------+

   *---------------------------------------------------------------------------*
   |                                                                           |
   |                       DISTRIBUTED ANSYS RUN COMPLETED                     |
   |                                                                           |
   |---------------------------------------------------------------------------|
   |                                                                           |
   | Ansys 2022 R1               Build 22.1         UP20211129     WINDOWS x64 |
   |                                                                           |
   |---------------------------------------------------------------------------|
   |                                                                           |
   | Database Requested(-db)  1024 MB    Scratch Memory Requested      1024 MB |
   | Maximum Database Used      15 MB    Maximum Scratch Memory Used    142 MB |
   |                                                                           |
   |---------------------------------------------------------------------------|
   |                                                                           |
   |        CP Time      (sec) =          4.406       Time  =  22:42:02        |
   |        Elapsed Time (sec) =         13.000       Date  =  11/18/2026      |
   |                                                                           |
   *---------------------------------------------------------------------------*
  ```

## 9. Gate B Status
**Approved for Stage C.**
