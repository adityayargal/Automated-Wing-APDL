# Automated Wing Rib Cutout Optimization Pipeline
### Finite Element Analysis (ANSYS APDL) to Machine Learning Surrogate Modeling

---

## 1. Executive Summary & Project Objective

In modern aerospace structural design, aircraft wing ribs serve as primary load-carrying bulkheads that maintain the aerodynamic airfoil profile, stabilize the wing skin panels against aeroelastic buckling, and transfer aerodynamic suction and pressure loads into the main front and rear spars. To minimize aircraft empty weight while preserving structural integrity, wing rib webs are engineered with lightening cutouts (circular and elliptical holes).

This project establishes an **end-to-end automated computational framework** coupling:
1. **High-Fidelity Finite Element Analysis (FEA)** driven in batch mode via **ANSYS Mechanical APDL (Parametric Design Language)**.
2. **Robust Python Automation Architecture** operating across a hybrid Linux (WSL2) to Windows Native subsystem.
3. **Design Space Exploration & Sampling** using Latin Hypercube Sampling (LHS) with geometric constraints and structural symmetry.
4. **Multi-Objective Pareto Optimization** resolving the trade-offs between structural mass minimization, stress concentrations, and global bending stiffness.
5. **Machine Learning Surrogate Modeling** providing microsecond-level forward evaluations for active learning and real-time design synthesis.

### Primary Engineering Objectives
* **Objective 1 (Mass Minimization)**: Maximize lightening hole area to reduce structural mass ($\min M$).
* **Objective 2 (Stress Constraint)**: Ensure peak von Mises stress meets an aerospace safety factor of $1.5$ against yield ($\sigma_{\text{constraint}} \le 230.0\text{ MPa}$ for Aluminum 2024-T3).
* **Objective 3 (Deflection Constraint)**: Ensure maximum vertical deflection does not compromise wing skin curvature ($\delta_{\max} \le 0.3629\text{ mm}$).
* **Objective 4 (Structural Efficiency)**: Maximize specific stiffness ($E = \text{Stiffness} / \text{Mass}$).

---

## 2. Wing Rib Configuration & Numerical Definition

```
                        Aerodynamic Line Load q = 94.51 N/mm
         ↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓
   +------------------------------------------------------------------+  y = 70 mm
   |       Top Cap Flange (4 mm tall x 3 mm thick, REAL=2)           |
   +==================================================================+  y = 66 mm
   |                                                                  |
   |                               (Cutout)                           |
   |               o <--- (W, H) or (D) centered at (X, Y=35) ---> o  |
   |                                                                  |
   |                   Web (1.5 mm thick, REAL=1)                     |
   |                                                                  |
   +==================================================================+  y = 4 mm
   |      Bottom Cap Flange (4 mm tall x 3 mm thick, REAL=2)          |
   +------------------------------------------------------------------+  y = 0 mm
   x = 0 mm                                                           x = 200 mm
  (Clamped)                                                          (Clamped)
```

### A. Numerical Dimensions & Geometric Specification
An aircraft wing rib is defined numerically by its chord length, section depth, web gauge, and flange stiffeners:
* **Chord Length ($L_{\text{web}}$)**: $200.0\text{ mm}$ (representing an inter-spar rib bay).
* **Total Depth ($H_{\text{web}}$)**: $70.0\text{ mm}$ (aerodynamic rib height).
* **Web Thickness ($t_{\text{web}}$)**: $1.5\text{ mm}$ (`REAL=1`, plane stress with thickness).
* **Flange Stiffeners (Caps)**:
  * Top Flange: Height $h_f = 4.0\text{ mm}$ ($y \in [66.0, 70.0]\text{ mm}$), thickness $t_f = 3.0\text{ mm}$ (`REAL=2`).
  * Bottom Flange: Height $h_f = 4.0\text{ mm}$ ($y \in [0.0, 4.0]\text{ mm}$), thickness $t_f = 3.0\text{ mm}$ (`REAL=2`).
  * Net Clear Web Height: $h_{\text{clear}} = 70.0 - 2(4.0) = 62.0\text{ mm}$.
* **Material Selection**: Aerospace High-Strength Aluminum Alloy **2024-T3**
  * Young's Modulus ($E$): $72,000.0\text{ MPa}$ ($72.0\text{ GPa}$)
  * Poisson's Ratio ($\nu$): $0.33$
  * Mass Density ($\rho$): $2.78 \times 10^{-9}\text{ tonne/mm}^3$ ($2,780\text{ kg/m}^3$)
  * Tensile Yield Strength ($S_y$): $345.0\text{ MPa}$
  * Allowable Design Stress ($\sigma_{\text{allow}}$): $S_y / 1.5 = 230.0\text{ MPa}$
* **Boundary Conditions**: Fixed clamped supports at both rib ends ($x = 0\text{ mm}$ and $x = 200\text{ mm}$, $U_x = U_y = 0$), simulating rigid mechanical attachment to spar vertical stiffeners.
* **Aerodynamic Design Load**: Uniform transverse line load $q = 94.51\text{ N/mm}$ applied downward along the upper flange edge, producing a total vertical shear resultant:
  $$P_{\text{total}} = q \times L_{\text{web}} = 94.51\text{ N/mm} \times 200.0\text{ mm} = 18,902.0\text{ N}$$

### B. Analytical Properties of the Solid Baseline
* **Analytical Solid Mass**:
  $$V_{\text{analytic}} = 2 \times (200 \times 4 \times 3) + (200 \times 62 \times 1.5) = 4,800 + 18,600 = 23,400\text{ mm}^3$$
  $$M_{\text{solid}} = 23,400\text{ mm}^3 \times 2.78 \times 10^{-6}\text{ kg/mm}^3 = \mathbf{0.065052\text{ kg}}\ (65.052\text{ g})$$
* **Composite Section Moment of Inertia ($I_{\text{composite}}$)**:
  * Web contribution: $I_{\text{web}} = \frac{1.5 \times 62^3}{12} = 29,791.0\text{ mm}^4$
  * Flange contribution (Parallel Axis Theorem, $\bar{y} = 33.0\text{ mm}$):
    $$I_{\text{flanges}} = 2 \times \left[\frac{3 \times 4^3}{12} + (3 \times 4) \times 33.0^2\right] = 32 + 26,136 = 26,168.0\text{ mm}^4$$
  * Total Section Moment of Inertia: $I_{\text{composite}} = 29,791 + 26,168 = \mathbf{55,959.0\text{ mm}^4}$
* **Composite Beam-Theory Deflection Validation**:
  * Bending component: $\delta_{\text{bend}} = \frac{q L^4}{384 E I} = \frac{94.51 \times 200^4}{384 \times 72,000 \times 55,959} = 0.0977\text{ mm}$
  * Shear component: $\delta_{\text{shear}} = \frac{f_s q L^2}{8 G A_{\text{web}}} = \frac{1.2 \times 94.51 \times 200^2}{8 \times 27,068 \times (62 \times 1.5)} = 0.1118\text{ mm}$
  * Total analytical deflection: $\delta_{\text{beam}} = 0.0977 + 0.1118 = \mathbf{0.2095\text{ mm}}$
  * FEA Solid Flanged Baseline: $\delta_{\text{FEA}} = \mathbf{0.2150\text{ mm}}$ (discrepancy $< 2.5\%$).

---

## 3. Engineering Terminology & Physics-Based Metrics

1. **`PLANE183` 2D Element**: 8-node quadratic structural solid element with plane stress and thickness inputs, offering high-order quadratic shape functions capable of capturing curved cutout boundaries and steep stress gradients without shear locking.
2. **Ligament**: The minimum remaining material thickness between the cutout rim and the flange-web junction line:
   $$\text{Ligament} = \frac{62.0 - D}{2}\quad (\text{Circle}), \quad \text{Ligament} = \frac{62.0 - H}{2}\quad (\text{Ellipse})$$
3. **Baseline Footprint Stress ($\sigma_{\text{footprint}}$)**: The maximum von Mises stress occurring within the solid baseline web over the exact geometric footprint occupied by the prospective cutout.
4. **Local Stress Concentration Factor ($K_t$)**:
   $$K_t = \frac{\sigma_{\text{boundary}}}{\sigma_{\text{footprint}}}$$
   Measures the true local notch severity relative to the undisturbed stress field.
5. **Constraint Metric ($\sigma_{\text{constraint}}$)**:
   $$\sigma_{\text{constraint}} = \max\left(\sigma_{\text{vm}}(30 < x < 170\text{ mm}),\ \sigma_{\text{boundary}}\right)$$
   Filters out localized Saint-Venant support singularities at the clamped corners ($x=0$ and $x=200\text{ mm}$), ensuring optimization evaluates true structural capacity.
6. **Stress Floor ($\approx 147.2\text{ MPa}$)**: In the flanged web, the solid web experiences an intrinsic bending peak of $147.186\text{ MPa}$ near $(x \approx 32\text{ mm}, y \approx 36\text{ mm})$. For small cutouts placed near midspan, the global constraint metric cannot fall below this floor.
7. **Structural Stiffness ($K$)**:
   $$K = \frac{P_{\text{total}}}{\delta_{\max}} = \frac{18,902.0\text{ N}}{\delta_{\max}}\quad [\text{N/mm}]$$
8. **Structural Efficiency ($E$)**:
   $$E = \frac{K}{M} = \frac{P_{\text{total}}}{\delta_{\max} \cdot M}\quad [\text{N/mm/kg}]$$

---

## 4. Software Architecture & The WSL Interop Paradigm

The pipeline operates across a hybrid Fedora Linux (WSL2) and Windows native host environment. The Python controller scripts run in Linux, driving the Windows native APDL binary (`ANSYS221.exe`) through headless subprocess calls adhering to the **Three WSL Interop Rules**:

```mermaid
flowchart LR
    A["Python Pipeline (WSL2 Linux)<br>/home/adii/APDL_API"] -->|Parametric APDL Gen| B["Shared Directory<br>/mnt/c/ribtest (C:\ribtest)"]
    B -->|Headless Exec with stdin=DEVNULL| C["ANSYS APDL Solver (Win64)<br>C:\Program Files\...\ANSYS221.exe"]
    C -->|Results.txt, .rst, .err| B
    B -->|Nodal Stress & Metrics Parser| A
    A -->|Post-hoc Analysis & Feasibility| D["CSV Datasets & Pareto Plots"]
```

### The Three WSL Interop Rules
1. **Working Directory Rule**: The process execution working directory must always be a native Windows filesystem path (`cd /mnt/c/ribtest`). Executing Windows binaries from WSL paths (`/home/...`) introduces UNC pathing (`\\wsl.localhost\...`), triggering runtime crashes.
2. **Windows Path Quoting Rule**: Input (`-i`), output (`-o`), and directory (`-dir`) arguments must be resolved with `wslpath -w` and single-quoted or double-escaped to prevent shell backslash stripping.
3. **Standard Input Detachment Rule**: Always redirect standard input from `/dev/null` (`< /dev/null` or `stdin=subprocess.DEVNULL`). This prevents the Windows console subsystem from blocking on Linux pseudo-terminal handles.

---

## 5. Detailed Breakdown of Project Phases

```mermaid
flowchart TD
    A["Phase A: Baseline Solid Model"] --> B["Phase B: Beam Theory Validation"]
    B --> C["Phase C: Circle Mesh Convergence"]
    C --> D["Phase D: Peterson Kt Benchmark"]
    D --> E["Phase E: First Cutouts (E1, E2, E3)"]
    E --> F["Phase F: Corner Case Envelope & Robustness"]
    F --> G["Phase G: LHS Batch Driver Architecture"]
    G --> H["Phase H: Load Calibration (q = 94.51 N/mm)"]
    H --> FL["Flange Integration (4x3 mm Caps)"]
    FL --> SW["Position Sweep (36 Cases)"]
    SW --> DS["Datasets: Circle (65) & Ellipse (90)"]
    DS --> PO["Pareto Optimization & Sensitivity"]
    PO --> MV["Direct Refined Mesh Verification"]
    MV --> ML["ML Surrogate Modeling Plan"]
```

### Phase A: Solid Web Formulation & APDL Automation
* **Script**: [stage_step2_flanges.py](file:///home/adii/APDL_API/src/apdl_pipeline/stage_step2_flanges.py)
* **Goal**: Generate fully parametric APDL model of a $200 \times 70\text{ mm}$ beam using 2D `PLANE183` elements, apply clamped ends, top edge line load, and extract nodal coordinates, element volumes, and von Mises stresses.

### Phase B: Dual Mass Check & Analytical Benchmark
* **Results**:
  * Mass from element volume summation: $23,400.0\text{ mm}^3 \times 2.78 \times 10^{-6} = \mathbf{0.065052\text{ kg}}$.
  * Mass from analytical CAD geometry: $\mathbf{0.065052\text{ kg}}$ (**$0.0000\%$ difference**).
  * Baseline max constraint node: Node 2555 located at $(x = 32.0\text{ mm}, y = 36.0\text{ mm})$, with $\sigma_{\text{vm}} = 109.02\text{ MPa}$ at $q=70$ ($147.19\text{ MPa}$ at $q=94.51$).
  * Beam theory deflection: $0.2095\text{ mm}$ vs FEA $0.2150\text{ mm}$ ($2.5\%$ agreement).

### Phase C: Circular Cutout Mesh Convergence ($D=30\text{ mm}, X=100\text{ mm}$)
* **Script**: [stage_c.py](file:///home/adii/APDL_API/src/apdl_pipeline/stage_c.py)
* **Goal**: Refine the cutout boundary edge size $e_{\text{cut}}$ iteratively until the peak von Mises stress changes by less than $3.0\%$.
* **Results**: Level 1 ($2.0\text{ mm}$) $\to$ Level 2 ($1.0\text{ mm}$) $\to$ Level 3 ($0.5\text{ mm}$) $\to$ Level 4 ($0.25\text{ mm}$). Step change dropped to **$0.042\% \ll 3.0\%$**, confirming asymptotic convergence.

### Phase D: Classical Peterson Stress Concentration ($K_t$) Benchmark
* **Script**: [stage_d.py](file:///home/adii/APDL_API/src/apdl_pipeline/stage_d.py)
* **Goal**: Model a wide tension plate with circular hole ($W/D \ge 5$) under uniform axial traction $\sigma_{\text{nom}} = 10\text{ MPa}$.
* **Results**: FEA peak stress $= 30.635\text{ MPa} \implies K_{t,\text{FEA}} = \mathbf{3.0635}$. Peterson theoretical formula predicts $K_{t,\text{theory}} = \mathbf{3.0560}$. Error is **$0.245\%$**, rigorously verifying solver precision.

### Phase E: Initial Cutout Performance & Spatial Field Mapping
* **Updated Script**: [stage_e_flanged_update.py](file:///home/adii/APDL_API/src/apdl_pipeline/stage_e_flanged_update.py)
* **E1 (First Cutout Comparison)**: Circle $D=30\text{ mm}, X=100\text{ mm}$ saves **$4.53\%$ mass**, achieves local notch $K_t = 2.675$, and keeps constraint stress at $149.75\text{ MPa}$.
* **E2 (Circle Diameter Sweep)**: Sweep across $D \in [10, 15, 20, 30, 40, 45]\text{ mm}$ at midspan. Generated 6-panel performance figure: [circle_sweep_plot.png](file:///home/adii/APDL_API/circle_sweep_plot.png) and data: [circle_sweep.csv](file:///home/adii/APDL_API/circle_sweep.csv).
* **E3 (Nodal Stress Contour Comparison)**: Exported complete nodal stress fields ([baseline_nodal_stress.txt](file:///home/adii/APDL_API/baseline_nodal_stress.txt) and [d30_nodal_stress.txt](file:///home/adii/APDL_API/d30_nodal_stress.txt)). Generated synchronized comparison plot: [contour_comparison.png](file:///home/adii/APDL_API/contour_comparison.png).

### Phase F: Corner-Case Envelope & Geometric Robustness
* **Script**: [stage_f.py](file:///home/adii/APDL_API/src/apdl_pipeline/stage_f.py)
* **Goal**: Validate extreme parameter bounds (Circle $D \in \{20, 45\} \times X \in \{45, 155\}$, Ellipse $W \in \{25, 60\} \times H \in \{20, 45\} \times X \in \{45, 155\}$) and inject impossible geometries ($D \ge 70\text{ mm}$).
* **Results**: Verified that impossible cutouts are trapped by Python geometry validation and logged as `FAIL` without crashing batch execution.

### Phase G: Automated Batch Driver Architecture
* **Script**: [stage_g_driver.py](file:///home/adii/APDL_API/src/apdl_pipeline/stage_g_driver.py)
* **Goal**: Implement sequential batch runner with unique job folders, process timeouts (60s), automatic stale `.lock` deletion, crash detection via `.err` parsing, and idempotent resumption.

### Phase H: Load Calibration & Flange Stiffening
* **Script**: [stage_h.py](file:///home/adii/APDL_API/src/apdl_pipeline/stage_h.py) and [stage_step2_flanges.py](file:///home/adii/APDL_API/src/apdl_pipeline/stage_step2_flanges.py)
* **Goal**: Determine the calibrated line load $q$ such that the largest design space circular cutout ($D=45\text{ mm}, X=100\text{ mm}$) reaches exactly $90\%$ of allowable stress ($207.0\text{ MPa}$).
* **Calibration Result**: **$q = 94.51\text{ N/mm}$** yields $\sigma_{\text{constraint}} = 206.9986\text{ MPa}$ ($90.00\%$ of $230.0\text{ MPa}$). Frozen in [config.py](file:///home/adii/APDL_API/src/apdl_pipeline/config.py).

### Ellipse Mesh Convergence (Flanges ON)
* **Script**: [stage_ellipse_conv_flanges.py](file:///home/adii/APDL_API/src/apdl_pipeline/stage_ellipse_conv_flanges.py)
* **Parameters**: Worst-case slender ellipse $W=60.0\text{ mm}, H=20.0\text{ mm}$ ($\rho_{\min} = 3.333\text{ mm}$).
* **Convergence**: Mesh size refined from $1.5\text{ mm} \to 0.35\text{ mm}$. Final step change $= \mathbf{0.223\%} < 3.0\%$.

### Position Sweep (36 Cases) & Symmetry Exploitation
* **Script**: [stage_step3_position_sweep.py](file:///home/adii/APDL_API/src/apdl_pipeline/stage_step3_position_sweep.py)
* **Results**: Cutouts placed at $X < 70\text{ mm}$ experience severe shear reactions ($\sigma > 400\text{ MPa}$). Because the structure is symmetric about midspan ($X=100\text{ mm}$), all subsequent sampling was restricted to the stable window **$X \in [70.0, 100.0]\text{ mm}$**.

---

## 6. Datasets Generation & Feasibility Analysis

Datasets were generated via [stage_dataset_generator.py](file:///home/adii/APDL_API/src/apdl_pipeline/stage_dataset_generator.py) using Latin Hypercube Sampling (LHS) with fixed random seeds for deterministic reproducibility:

| Dataset | Sample Count | Bounds | Seed | Artifact File |
| :--- | :--- | :--- | :--- | :--- |
| **Circle Training** | 60 cases | $D \in [20, 42]\text{ mm},\ X \in [70, 100]\text{ mm}$ | 42 | [circle_dataset_train.csv](file:///home/adii/APDL_API/circle_dataset_train.csv) |
| **Circle Held-Out Test** | 5 cases | $D \in [20, 42]\text{ mm},\ X \in [70, 100]\text{ mm}$ | 101 | [circle_dataset_test.csv](file:///home/adii/APDL_API/circle_dataset_test.csv) |
| **Ellipse Training** | 80 cases | $W \in [25, 60], H \in [20, 42], X \in [70, 100]$ | 42 | [ellipse_dataset_train.csv](file:///home/adii/APDL_API/ellipse_dataset_train.csv) |
| **Ellipse Held-Out Test** | 10 cases | $W \in [25, 60], H \in [20, 42], X \in [70, 100]$ | 202 | [ellipse_dataset_test.csv](file:///home/adii/APDL_API/ellipse_dataset_test.csv) |
| **Combined Feasibility** | 155 cases | All Circle & Ellipse designs | — | [feasibility_analysis.csv](file:///home/adii/APDL_API/feasibility_analysis.csv) |

### Feasibility Summary
Under $q = 94.51\text{ N/mm}$, $\sigma \le 230\text{ MPa}$, $\delta \le 0.3629\text{ mm}$:
* **Circles**: 38 / 65 designs are feasible (**58.5%**).
* **Ellipses**: 19 / 90 designs are feasible (**21.1%**).
* **Mass Accuracy**: FEA mesh mass matches analytical mass within **$0.0018\%$** across all cases.

---

## 7. Pareto Optimization & Refinement Verification

### A. Optimum Selection from Data
Because mass depends strictly on cutout area ($A = \frac{\pi}{4} D^2$ or $\frac{\pi}{4} W H$), mass is completely independent of $X$. Among equal-mass designs, the optimum is determined by maximizing the stress margin:
$$\text{Margin} = 230.0\text{ MPa} - \sigma_{\text{constraint}}$$

Generated multi-panel Pareto figure: **[pareto_fronts.png](file:///home/adii/APDL_API/pareto_fronts.png)**:
* **Best Overall Circle**: $D=41.99\text{ mm}, X=92.45\text{ mm}$
  * Mass: **$59.28\text{ g}$** (**$8.88\%$ mass saved**), $\sigma = 226.48\text{ MPa}$, $\delta = 0.3457\text{ mm}$.
  * *High-Margin Alternative*: $D=41.13\text{ mm}, X=99.96\text{ mm}$ (Mass: $59.51\text{ g}$, $\sigma = 180.48\text{ MPa}$, **$49.52\text{ MPa}$ safety margin**).
* **Best Overall Ellipse**: $W=36.79\text{ mm}, H=41.13\text{ mm}, X=95.62\text{ mm}$
  * Mass: **$60.10\text{ g}$** (**$7.62\%$ mass saved**), $\sigma = 179.10\text{ MPa}$ (**$50.90\text{ MPa}$ safety margin**), $\delta = 0.3285\text{ mm}$.

### B. Load Sensitivity Table (Best Design: Circle $D=41.99, X=92.45$)
| Load $q$ (N/mm) | Scaling Factor | Stress $\sigma_{\text{constraint}}$ (MPa) | Stress Margin (MPa) | Max Disp $\delta$ (mm) | Feasibility |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **80.00** | 0.8465 | 191.71 | +38.29 | 0.2926 | **FEASIBLE** |
| **94.51** (Design) | 1.0000 | 226.48 | +3.52 | 0.3457 | **FEASIBLE** |
| **110.00** | 1.1639 | 263.60 | -33.60 | 0.4023 | **INFEASIBLE** |

### C. Direct Mesh Refinement Verification
High-density mesh refinement ($e_{\text{glb}} = 1.0\text{ mm}, e_{\text{cut}} = 0.35\text{ mm}$) executed via [stage_verify_refined.py](file:///home/adii/APDL_API/src/apdl_pipeline/stage_verify_refined.py):
* **Circle $D=42.0, X=100.0$**: Dataset $185.73\text{ MPa}$ vs Refined **$185.96\text{ MPa}$** (**$0.12\%$ difference**).
* **Ellipse $W=36.8, H=41.1, X=95.6$**: Dataset $179.10\text{ MPa}$ vs Refined **$179.28\text{ MPa}$** (**$0.10\%$ difference**).
* **Boundary Case $W=29.2, H=29.1, X=81.8$**: Dataset $230.14\text{ MPa}$ vs Refined **$230.99\text{ MPa}$** (**$0.37\%$ difference**).

---

## 8. Why Machine Learning is Relevant

### The Computational Bottleneck
In structural aircraft certification and Multidisciplinary Design Optimization (MDO), design loops require exploring millions of parameter variations across wing span stations. Even with automated batch execution, each ANSYS FEA solve requires $\sim 1\text{–}2$ seconds. Running an evolutionary algorithm or MCMC with $10^5$ iterations would require days of compute.

### The Role of Surrogate Models
Machine Learning models act as high-fidelity approximations ($f_{\text{ML}}(\mathbf{x}) \approx f_{\text{FEA}}(\mathbf{x})$) that evaluate in under $0.5\text{ milliseconds}$ ($> 2,000 \times$ speedup):
1. **Unified Geometric Formulation**:
   $$\mathbf{x} = [W, H, X] \in \mathbb{R}^3$$
   Circles naturally degenerate into ellipses where $W = H = D$.
2. **Exact Physics Retention**:
   Mass is **never predicted by ML**; it is calculated analytically:
   $$M(W, H) = M_{\text{solid}} - \rho \cdot t_{\text{web}} \cdot \frac{\pi}{4} W H$$
3. **Handling the $147.2\text{ MPa}$ Stress Floor**:
   * *Gradient-Boosted Trees (LightGBM)*: Piecewise-constant decision trees naturally fit non-differentiable plateaus and step functions.
   * *Gaussian Process Regression (GPR)*: Stationary kernels cannot fit sharp floors without ringing. The project introduces a **log-excess transformation**:
     $$y_{\log} = \ln\left(\max(\sigma_{\text{constraint}} - 147.18, 0.01)\right)$$
     guaranteeing strictly positive excess stress above the physical baseline floor.

---

## 9. Next Steps: Machine Learning & Active Learning

1. **Surrogate Model Training & Cross-Validation**:
   * Train Gradient-Boosted Decision Trees (`HistGradientBoostingRegressor`) and Gaussian Process Regressors (`Matern 5/2`).
   * Perform 5-fold cross-validation across the 140 training cases.
   * Evaluate MAE, MAPE, and $R^2$ on the 15 held-out test cases.
   * Benchmark direct feasibility classification vs thresholded stress regression.
2. **Bayesian Optimization & Global Pareto Synthesis**:
   * Use the trained GP posterior mean and covariance to compute Expected Improvement (EI).
   * Identify un-sampled global optima along the Pareto boundary.
3. **Closing the Loop with FEA**:
   * Run automated ANSYS verification runs on the surrogate-discovered optimal points.

---

## 10. Repository File Directory & Hyperlinks

### Source Code (`src/apdl_pipeline/`)
* [config.py](file:///home/adii/APDL_API/src/apdl_pipeline/config.py) — Geometric configurations, material constants, APDL code generator, geometric validity guards.
* [runner.py](file:///home/adii/APDL_API/src/apdl_pipeline/runner.py) — WSL-to-Windows subprocess execution engine, `.err` parser, process watchdog.
* [stage_step2_flanges.py](file:///home/adii/APDL_API/src/apdl_pipeline/stage_step2_flanges.py) — Flanged baseline model and composite beam theory validation.
* [stage_ellipse_conv_flanges.py](file:///home/adii/APDL_API/src/apdl_pipeline/stage_ellipse_conv_flanges.py) — Slender ellipse mesh convergence solver.
* [stage_step3_position_sweep.py](file:///home/adii/APDL_API/src/apdl_pipeline/stage_step3_position_sweep.py) — Longitudinal position sweep script.
* [stage_dataset_generator.py](file:///home/adii/APDL_API/src/apdl_pipeline/stage_dataset_generator.py) — Latin Hypercube Sampling dataset generator for Circle and Ellipse.
* [stage_update_status_and_feasibility.py](file:///home/adii/APDL_API/src/apdl_pipeline/stage_update_status_and_feasibility.py) — Post-hoc feasibility evaluator.
* [stage_reproduce_sweep.py](file:///home/adii/APDL_API/src/apdl_pipeline/stage_reproduce_sweep.py) — Automated driver reproduction tests.
* [stage_pareto_optimum.py](file:///home/adii/APDL_API/src/apdl_pipeline/stage_pareto_optimum.py) — Multi-objective Pareto frontier solver and sensitivity analysis.
* [stage_verify_refined.py](file:///home/adii/APDL_API/src/apdl_pipeline/stage_verify_refined.py) — Direct high-density mesh refinement verification.
* [stage_e_flanged_update.py](file:///home/adii/APDL_API/src/apdl_pipeline/stage_e_flanged_update.py) — Regenerates Stage E1-E3 under design load $q = 94.51\text{ N/mm}$.
* [git_utils.py](file:///home/adii/APDL_API/src/apdl_pipeline/git_utils.py) — Windows Git interop and automatic commit tracker.

### Datasets & Analysis CSVs
* [circle_dataset_train.csv](file:///home/adii/APDL_API/circle_dataset_train.csv) — 60 LHS circle training designs ($D \in [20, 42], X \in [70, 100]$).
* [circle_dataset_test.csv](file:///home/adii/APDL_API/circle_dataset_test.csv) — 5 held-out random circle test designs.
* [ellipse_dataset_train.csv](file:///home/adii/APDL_API/ellipse_dataset_train.csv) — 80 LHS ellipse training designs ($W \in [25, 60], H \in [20, 42], X \in [70, 100]$).
* [ellipse_dataset_test.csv](file:///home/adii/APDL_API/ellipse_dataset_test.csv) — 10 held-out random ellipse test designs.
* [feasibility_analysis.csv](file:///home/adii/APDL_API/feasibility_analysis.csv) — Complete 155-design feasibility analysis with stress and deflection margins.
* [circle_sweep.csv](file:///home/adii/APDL_API/circle_sweep.csv) — Circle size sweep ($D \in [10, 45]\text{ mm}$).
* [position_sweep.csv](file:///home/adii/APDL_API/position_sweep.csv) — Position sweep dataset (36 cases).

### Figures & Visualizations
* [pareto_fronts.png](file:///home/adii/APDL_API/pareto_fronts.png) — 3-panel Pareto frontiers: Mass vs Stress, Mass vs Efficiency, Mass vs Displacement.
* [circle_sweep_plot.png](file:///home/adii/APDL_API/circle_sweep_plot.png) — 6-panel performance sweep across circle diameters.
* [contour_comparison.png](file:///home/adii/APDL_API/contour_comparison.png) — Synchronized von Mises stress contours (Baseline vs Cutout $D=30\text{ mm}$).
* [position_sweep_plot.png](file:///home/adii/APDL_API/position_sweep_plot.png) — Stress and deflection distributions across longitudinal rib stations.
