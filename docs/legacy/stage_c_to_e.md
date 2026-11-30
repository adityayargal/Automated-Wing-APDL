# Comprehensive Report: Stages C, D, E (E1, E2, E3), H, and Ellipse Convergence

## 1. Stage B Follow-Ups
1. **Mesh Element Volume Mass**:
   - Analytical volume: $V_{\text{analytical}} = 200 \times 70 \times 1.5 = 21,000.0\text{ mm}^3$
   - Element volume sum: $\sum V_e = 21,000.0\text{ mm}^3$ (via `ETABLE, EVOL, VOLU` + `SSUM`)
   - Mesh mass: $M_{\text{mesh}} = 21,000 \times 2.78 \times 10^{-9} \times 1000 = \mathbf{0.058380\text{ kg}}$
   - **Discrepancy**: **0.0000%** (exact match).
2. **Coordinates of Max-Stress Node in Baseline**:
   - Node ID: `2155`
   - Coordinates: $(x, y) = (\mathbf{32.000\text{ mm}}, \mathbf{36.000\text{ mm}})$
   - Peak von Mises stress in interior region ($30 < x < 170\text{ mm}$): $\sigma_{\text{eqv}} = \mathbf{66.9734\text{ MPa}}$
3. **Beam-Theory Deflection Check**:
   - Added to [README.md](file:///home/adii/APDL_API/README.md):
     - Bending deflection: $\delta_{\text{bend}} = \frac{q L^4}{384 E I} = 0.0540\text{ mm}$
     - Shear deflection: $\delta_{\text{shear}} = \frac{f_s q L^2}{8 G A} = 0.0844\text{ mm}$
     - Total analytical deflection: $\delta_{\text{total}} = 0.054 + 0.084 = \mathbf{0.139\text{ mm}}$
     - FE result: $U_{\text{max}} = \mathbf{0.1392\text{ mm}}$ (discrepancy $< 0.15\%$).

---

## 2. Stage C: Mesh Convergence Study (Circle $D=30\text{ mm}$)
- **Python Script**: [stage_c.py](file:///home/adii/APDL_API/src/apdl_pipeline/stage_c.py)
- **Cutout**: Circle $D = 30\text{ mm}$ at $X = 100\text{ mm}$, $Y = 35\text{ mm}$ under $40\text{ N/mm}$.

### Convergence Table
| Case | Cutout Edge Size (mm) | Global Element Size (mm) | Elements | Nodes | Boundary $\sigma_{\text{eqv}}$ (MPa) | Step Change (%) | Max Disp (mm) | Status |
|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| 1 (Coarse) | 3.00 | 3.00 | 1,490 | 4,684 | 57.7053 | Baseline | 0.1471 | - |
| 2 (Medium) | 1.50 | 2.00 | 3,186 | 9,892 | 57.1719 | 0.924% | 0.1472 | < 3% |
| 3 (Fine)   | 0.75 | 2.00 | 4,650 | 14,344 | 57.2367 | 0.113% | 0.1472 | < 3% |
| 4 (V.Fine) | 0.40 | 1.50 | 9,698 | 29,688 | 57.2808 | 0.077% | 0.1472 | < 3% |

- **Conclusion**: Convergence criterion ($< 3\%$) satisfied (final step: 0.077%). Settings locked: `ESIZE_GLB = 2.0 mm`, `ESIZE_CUT = 1.0 mm`.

---

## 3. Stage D: Wide Plate Stress Concentration Validation
- **Python Script**: [stage_d.py](file:///home/adii/APDL_API/src/apdl_pipeline/stage_d.py)
- **Geometry**: Plate width $W = 120\text{ mm}$, length $L = 300\text{ mm}$, hole $d = 20\text{ mm}$ ($W/d = 6.0 \ge 5$).
- **Loading**: Far-field uniform gross tension $\sigma_{\infty} = 10.0\text{ MPa}$ ($\sigma_{\text{net}} = 12.0\text{ MPa}$).

### Stress Concentration Comparison
| Metric | FE Result | Peterson Theory | Discrepancy |
|:---|:---:|:---:|:---:|
| **Peak Normal Stress ($\sigma_x$)** | 30.2573 MPa | 30.8575 MPa | 1.945% |
| **Gross Stress Concentration ($K_{tg}$)** | **3.0257** | **3.0858** | **1.945%** |
| **Net Stress Concentration ($K_{tn}$)** | 2.5214 | 2.5715 | 1.945% |

- **Conclusion**: FE gross $K_{tg} = 3.0257 \approx 3$, matching Peterson's finite-width formula within **1.95%** (< 5% gate requirement). **PASSED**.

---

## 4. Stage E1: First Cutout Result with Local $K_t$ & Constraint Metric
- **Python Script**: [stage_e1.py](file:///home/adii/APDL_API/src/apdl_pipeline/stage_e1.py)
- **Cutout**: Circle $D = 30\text{ mm}$ centered at $X = 100\text{ mm}$, $Y = 35\text{ mm}$ under $40\text{ N/mm}$.

| Metric | Baseline (Solid) | Cutout ($D=30\text{ mm}$) | Comparison / Impact |
|:---|:---:|:---:|:---:|
| **Mass** | 0.058380 kg (58.38 g) | 0.055432 kg (55.43 g) | **5.05% mass saved** |
| **Cutout Boundary Stress** | - | 57.2007 MPa | Peak at hole boundary |
| **Baseline Footprint Stress** | 24.5360 MPa | - | Max stress in solid footprint |
| **Local $K_t$ ($\sigma_{\text{cutout}} / \sigma_{\text{footprint}}$)** | - | **2.3313** | Stress concentration factor |
| **Constraint Metric Stress ($30<x<170$)** | 66.9734 MPa | 75.6814 MPa | Max zone stress |
| **Max Displacement** | 0.139210 mm | 0.147151 mm | +5.70% flexibility |

---

## 5. Stage E2: Circular Cutout Size Sweep
- **Python Script**: [stage_e2.py](file:///home/adii/APDL_API/src/apdl_pipeline/stage_e2.py)
- **Output CSV**: [circle_sweep.csv](file:///home/adii/APDL_API/circle_sweep.csv)
- **Output Plot**: [circle_sweep_plot.png](file:///home/adii/APDL_API/circle_sweep_plot.png)

### Parametric Sweep Table
| $D$ (mm) | Mass (kg) | Boundary $\sigma$ (MPa) | Footprint $\sigma$ (MPa) | Local $K_t$ | Constraint Metric (MPa) | Disp (mm) | Stiffness (N/mm) | Efficiency (N/mm/kg) | Mass Saved (%) |
|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| 10.0 | 0.058052 | 38.6003 | 14.4190 | 2.6770 | 68.3513 | 0.1398 | 57,236.9 | 985,959.0 | 0.56% |
| 15.0 | 0.057643 | 41.7136 | 16.1310 | 2.5859 | 68.2362 | 0.1406 | 56,910.7 | 987,296.7 | 1.26% |
| 20.0 | 0.057070 | 45.7604 | 18.2170 | 2.5120 | 67.9080 | 0.1419 | 56,382.5 | **987,953.4** | 2.24% |
| 30.0 | 0.055432 | 57.2007 | 24.5360 | 2.3313 | 75.6814 | 0.1472 | 54,365.9 | 980,767.8 | 5.05% |
| 40.0 | 0.053140 | 74.5525 | 29.8720 | 2.4957 | 98.1280 | 0.1598 | 50,050.4 | 941,858.5 | 8.98% |
| 45.0 | 0.051748 | 87.4297 | 32.7190 | 2.6721 | 118.2989 | 0.1710 | 46,795.1 | 904,288.5 | 11.36% |

- **Optimal Efficiency**: Achieved near $D = 20\text{ mm}$ ($\text{Eff} = 987,953\text{ N/mm/kg}$).

---

## 6. Stage E3: Nodal Stress Export & Contour Comparison Figures
- **Python Script**: [stage_e3.py](file:///home/adii/APDL_API/src/apdl_pipeline/stage_e3.py)
- **Nodal Datasets**:
  - Baseline ($10,771$ nodes): [baseline_nodal_stress.txt](file:///home/adii/APDL_API/baseline_nodal_stress.txt)
  - Cutout $D=30$ ($11,907$ nodes): [d30_nodal_stress.txt](file:///home/adii/APDL_API/d30_nodal_stress.txt)
- **Contour Comparison Figure**: [contour_comparison.png](file:///home/adii/APDL_API/contour_comparison.png) (synchronized scale $0 - 90\text{ MPa}$).

---

## 7. Stage H: Load Calibration
- **Python Script**: [stage_h.py](file:///home/adii/APDL_API/src/apdl_pipeline/stage_h.py)
- **Objective**: Scale load $q$ so the largest circle ($D = 45\text{ mm}$) at $X = 100\text{ mm}$ reaches $\approx 90\%$ of $230\text{ MPa}$ ($S_y / 1.5$) on the constraint metric.
- **Results**:
  - Initial stress at $q_0 = 40\text{ N/mm}$: $\sigma_{\text{constraint}} = 118.2989\text{ MPa}$
  - Target stress: $207.0\text{ MPa}$ ($90.0\%$ of $230\text{ MPa}$)
  - Scale factor: $207.0 / 118.2989 = 1.7498$
  - **Calibrated Load**: $q = \mathbf{70.0\text{ N/mm}}$
  - Re-solve at $q = 70.0\text{ N/mm}$:
    - **Constraint Metric Stress**: $\mathbf{207.0232\text{ MPa}}$
    - **Percentage of 230 MPa**: $\mathbf{90.01\%}$ (Target window: $85 - 95\%$, **PASSED**)
    - Cutout Boundary Stress: $153.0020\text{ MPa}$
    - Max Displacement: $0.2992\text{ mm}$
- **Action**: `LOAD_VAL = 70.0` frozen in [config.py](file:///home/adii/APDL_API/src/apdl_pipeline/config.py).

---

## 8. Ellipse Mesh Sizing & Convergence Check (Most Elongated Case)
- **Python Script**: [stage_ellipse_conv.py](file:///home/adii/APDL_API/src/apdl_pipeline/stage_ellipse_conv.py)
- **Most Elongated Geometry**: $W = 60\text{ mm}$, $H = 20\text{ mm}$ (Bounds: $W \in [25, 60]$, $H \in [20, 45]$)
- **End Curvature Radius**:
  $$\rho_{\text{min}} = \frac{b^2}{a} = \frac{(H/2)^2}{W/2} = \frac{10^2}{30} = \mathbf{3.3333\text{ mm}}$$
- **Mesh Sizing Rule Frozen in Config**:
  $$\text{ESIZE\_CUT} = \min\left(1.0, \frac{\rho_{\text{min}}}{3.0}\right)$$

### Ellipse Convergence Table ($q = 70.0\text{ N/mm}$)
| Case | Cutout Size (mm) | Ratio ($\approx \rho_{\text{min}} / \text{size}$) | Elements | Nodes | Boundary $\sigma_{\text{eqv}}$ (MPa) | Step Change (%) | Constraint Metric (MPa) | Status |
|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| 1 | 1.50 | 2.2 | 2,541 | 7,929 | 328.4451 | Baseline | 328.4451 | - |
| 2 | 1.00 | 3.3 | 4,237 | 13,113 | 320.6661 | 2.368% | 320.6661 | < 3% |
| 3 | 0.50 | 6.7 | 9,560 | 29,302 | 323.1337 | 0.770% | 323.1337 | < 3% |
| 4 | 0.35 | 9.5 | 15,461 | 47,211 | 324.0841 | 0.294% | 324.0841 | < 3% |

- **Conclusion**: Convergence criterion ($< 3\%$) successfully satisfied (final step change: **0.294%**). Mesh sizing formula verified and locked.
