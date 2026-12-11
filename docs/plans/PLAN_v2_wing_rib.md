# Plan v2.1: Defensible Wing Rib Study (CS-23 inter-spar rib, shell + buckling)

> **Update (2026-12-11):** this document describes the day-1 model, which put the load on the flange rivet line. The final model loads the web in its own plane and solves both hinged and clamped edges. See the [README](../../README.md) and [results](../v2/surrogate_results.md).

Status: **v2.1, revised after an independent check of the Gemini spec (section 3).** Approved direction: CS-23 reference, native Windows, uv, GitHub.
Last updated: 2026-11-30 (day 1 complete: see section 13)

Tags used for every parameter:
- **[REG]** regulation
- **[LIT]** textbook/handbook, cited in the report
- **[TYP]** typical for the aircraft class (a stated assumption)
- **[SENS]** checked with a sensitivity run
- **[DER]** derived in this project (hand calculation in `docs/load_derivation.md`)

---

## 0. Summary

The legacy v1 study (200 × 70 mm clamped rectangle, back-calculated load, 30 mm exclusion window) is replaced by:
- a **formed sheet-metal inter-spar rib** of a generic CS-23 light aeroplane, NACA 2412 section,
- meshed with **shell elements in 3D**,
- under **derived air and crushing loads**,
- with **linear static + eigenvalue buckling**,
- verified against closed-form hand calculations.

The governing failure mode is **web buckling**, not yield. Estimate: ultimate web shear ~5–15 MPa vs elastic shear-buckling stress ~5–16 MPa for t = 0.6–1.0 mm. That is why lightening holes (and lips/beads) are the interesting design question.

Legacy v1 is kept in the repo (`src/apdl_pipeline/`, `legacy/`), ported to native Windows, as the documented history and as the source of reusable automation.

---

## 1. Reference aircraft and rib station

| Parameter | Value | Tag |
|---|---|---|
| Class | Generic 4-seat light aeroplane, CS-23 / 14 CFR 23, normal category | [TYP] |
| MTOW | 1100 kg → W = 10.79 kN | [TYP] |
| Wing area S, span b | 16.2 m², 11.0 m (cantilever wing assumed) | [TYP] |
| W/S | 666 Pa | [DER] |
| n_lim / factor of safety / n_ult | 3.8 / 1.5 / 5.7 | [REG] (CS-23 normal-category limit load factor, FS 1.5; exact clauses cited in the report) |
| **Rib station** | **η = 0.3 of semi-span** (y = 1.65 m) | [TYP][SENS] (η = 0 and 0.5 as sensitivity) |
| Spanwise lift factor | **Schrenk** (rectangular planform): 1.107 at η = 0.3 (elliptic only: 1.215; root elliptic 4/π = 1.273 as upper bound) | [LIT][DER] |
| Airfoil / chord | NACA 2412, c = 1500 mm | [LIT][TYP] |
| Spars | Front 0.20c, rear 0.65c → inter-spar length 675 mm, depth 124–180 mm | [TYP][SENS] |
| Rib spacing s | 350 mm | [TYP][SENS] (300–400) |
| Skin thickness | 0.8 mm (rib contour offset inward by the skin thickness) | [TYP] |

## 2. Material

Al 2024-T3 sheet: E = 72.4 GPa, ν = 0.33, ρ = 2780 kg/m³ [LIT].
- Allowables Fty, Ftu, Fsu are B-basis from MMPDS if accessible; otherwise from an openly citable source, clearly labelled "typical, not design allowable".
- Chosen over 7075-T6 because buckling depends on stiffness (E nearly equal), and 2024 has better fatigue/damage tolerance and formability.

## 3. Independent check of the Gemini spec (2026-11-30)

| Claim | Decision |
|---|---|
| Shell elements in 3D, 15 mm bent flanges, t_w 0.6–1.2 | **Accepted** |
| 2024-T3 over 7075-T6 | **Accepted** |
| ×4/π elliptic spanwise factor | **Replaced** by Schrenk at the chosen station (1.107 at η = 0.3). 4/π applies only at the root under a pure elliptic distribution, so it is kept as an upper-bound sensitivity. |
| 60% of the chord load on the inter-spar segment | **Rejected as baseline.** Thin-airfoil loading (flat-plate + camber parts, c_l 1.0–1.5) puts **38–40%** of section lift between 0.20c and 0.65c (~55% is ahead of the front spar). Baseline uses the derived ~40%; 60% kept as a conservative sensitivity case. |
| 70% upper / 30% lower cap split | **Accepted as a labelled assumption** + sensitivity (60/40, 80/20). Both parts load the rib upward; the split mainly affects cap loads. |
| Crushing load 0.73–1.30 kN, mandatory | **Mandatory: accepted. Magnitude: rejected.** Cantilever wing-box estimate at ultimate: **~2.0–3.1 kN per cap at η = 0.3** (cover design stress 200–300 MPa), ~4.8–7.2 kN at the root. Will be derived from a defined wing box. Crushing ∝ M², so limit-load crushing = ultimate / 2.25 (not / 1.5). |
| BCs UY = UZ = 0 at spar lines, UX at one node, UZ = 0 on cap rivet lines | **Accepted** (agrees with the physical reasoning). Sensitivities kept. |
| Static + eigenvalue buckling, mesh convergence, Megson/Niu/Bruhn checks, holes/stiffener trade | **Accepted**, made concrete in sections 5–7 |
| *Missing from Gemini:* rib station, end flanges for spar attachment, skin shear-flow load path, limit vs ultimate for nonlinear crushing, shear + compression interaction | **Added** in this plan |

## 4. Loads (all derived in `docs/load_derivation.md`)

- **Section load per rib (ultimate):** P_rib = n_ult · (W/S) · s · c · k_span = 5.7 × 666 × 0.35 × 1.5 × 1.107 ≈ **2.21 kN** [DER]
- **LC1 air load (inter-spar):** P_IS = f_IS · P_rib, with f_IS ≈ 0.40 from the thin-airfoil chordwise distribution (≈ 0.88 kN ultimate).
  - Applied as running loads w(x) shaped by that distribution, on the upper flange rivet line (70%) and the lower flange rivet line (30%), both acting upward.
  - Sensitivity: f_IS = 0.60, split 60/40 and 80/20, k_span = 1.273.
- **LC2 crushing:** w_c = σ_cov · t_eff · s · κ, with κ = M/(E·I_box), at η = 0.3.
  - Uses an idealised wing box (two covers + spar caps sized to σ_cov at ultimate) [LIT: Niu, Megson].
  - Applied as equal and opposite inward running loads on the top and bottom flange lines, uniform along the chord.
- **LC3 = LC1 + LC2**, built **separately at limit and at ultimate** (LC2 scales with n², LC1 with n).
- Not included (stated limitation): torsion shear-flow redistribution from the nose segment through the skin, fuel/inertia relief, gust cases.

## 5. Exact FEA setup (model M-S)

**Coordinates:** X chordwise (origin at the front spar), Y up, Z spanwise.

**Geometry (generated by APDL from the NACA 2412 equations):**
- **Web:** plane Z = 0. Top/bottom edges follow the NACA 2412 upper/lower surfaces minus the 0.8 mm skin, between x = 0.20c and 0.65c.
- **Cap flanges:** 15 mm wide, bent along the top and bottom web edges into +Z (formed C-section rib, one-sided). Sharp corners (no bend radius, stated simplification).
- **End flanges:** 15 mm into +Z at both spar lines (how the rib attaches to the spar webs).
- **Holes:** n ∈ {1, 2, 3} circular holes centred on the local mid-depth line. d = r_d · h(x_c). Ligament ≥ 0.5 d, edge distance ≥ 0.25 h(x_c). Invalid geometry is rejected before solving.
- Lipped holes (v2.1 stretch): 45° conical or 90° lip of height 3–8 mm.

**Elements and mesh:**
- SHELL181, full integration (KEYOPT(3)=2); SECTYPE,SHELL with thickness t_w on web and flanges.
- Global size ≈ 3 mm; hole edges ≈ π d / 64; corners refined.
- V5 checks SHELL281 and mesh refinement (GCI).

**Material:** MP,EX 72400 / PRXY 0.33 / DENS 2.78e-9 (N, mm, t).

**Boundary conditions:**
- **Baseline:**
  - End-flange rivet lines (front and rear spar): UY = UZ = 0.
  - Front spar mid-height node: UX = 0.
  - Cap-flange rivet lines (flange centre line): **UZ = 0 and ROTX = 0** (continuous skin over equal bays has zero spanwise slope at the rib). UX, UY and the other rotations are free (conservative: no skin acting as an extra flange).
    - *Day-1 change:* Gemini's "UZ only" lets the one-sided C-rib twist under the eccentric rivet-line load (u_max 14.5 mm, λ₁ 0.86). ROTX-free is kept as the lower-bound sensitivity case.
- **Sensitivities:** spar lines also restrained in ROTX/ROTY/ROTZ (clamped); cap ROTX restraint removed; cap UZ restraint removed.

**Loads:** running loads applied as nodal forces on the rivet-line nodes, integrated from w(x) (load equilibrium checked, V6).

**Solution sequence per case:**
1. `ANTYPE,STATIC` + `PSTRES,ON` → static stresses/deflections
2. `ANTYPE,BUCKLE`, `BUCOPT,LANB,6` → λ1…λ6 (check for negative eigenvalues), `MXPAND` for mode shapes of selected cases
3. Run for LC1, LC2 and LC3 at **limit** and at **ultimate** (LC3 separately because it isn't proportional)

**Outputs (results.json per case):**
- mass (element sum + analytic)
- max von Mises in web/flanges; the excluded band is only the 1–2 elements at restrained lines, documented and shown to be mesh-dependent
- max shear stress in the web, max hole-edge stress, max |U|
- λ1…λ6 and the mode location (bay/hole)
- reaction sums
- margins: MS_y (limit, Fty), MS_u (ultimate, Ftu), MS_buck = λ1 − 1 (limit)

**Feasibility:** MS_y ≥ 0, MS_u ≥ 0, **no buckling below limit load** (λ1 ≥ 1 for LC3-limit). Variant: λ1 ≥ 1 at ultimate.

**Cross-check model M-P:** PLANE183 plane stress of the same web outline (reuses the v1 generator) for in-plane stress (V4).

## 6. Hand-calculation verification (each compared with FE in `docs/verification.md`)

| # | Hand calculation | Source | FE quantity compared |
|---|---|---|---|
| H1 | Load derivation: W/S, n, Schrenk, tributary width, chordwise fraction | [REG][LIT] | Sum of applied nodal forces |
| H2 | Rib as a beam between spars: reactions, V(x), M(x); web shear flow q = V/h(x), τ = q/t; cap force P = M/h(x) | Megson (rib/beam idealisation) | Reaction sums; τ at sections (path/section cut); flange axial force |
| H3 | Crushing load from the wing-box curvature | Niu / Megson | Applied LC2 forces; web σ_y ≈ w_c / t away from holes |
| H4 | Shear buckling of the solid web panel: τ_cr = k_s π²E/(12(1−ν²)) (t/b)², k_s from SS (5.35+4(b/a)²) and clamped (8.98+5.6(b/a)²) bounds | Bruhn C5 / Timoshenko | λ1 of the no-hole model under shear-dominated LC1 (must lie between the bounds) |
| H5 | Compression buckling of the web under crushing (wide-plate / plate with loaded long edges) | Bruhn C5 | λ1 under LC2 alone |
| H6 | Combined shear + compression interaction R_c + R_s² ≤ 1 | Bruhn C5 | λ1 under LC3 |
| H7 | Hole effect on shear buckling (perforated-plate reduction vs d/h) and Kuhn's empirical method for webs with (flanged) lightening holes | Roberts & Azizian (1984); Kuhn / Bruhn | λ1 vs d/h trend |
| H8 | Stress concentration: hole in pure shear, σ_max ≈ 4τ (infinite plate) | Peterson | Hole-edge stress in the shear-dominated bay |
| H9 | Flange crippling of the 15 mm cap flanges | Gerard / Needham, Bruhn C7 | Cap compressive stress vs crippling allowable |

## 7. Code verification ladder (before any dataset)

| # | Check | Pass |
|---|---|---|
| V1 | Mass: element sum vs CAD | < 0.1% |
| V2 | SS rectangular plate in pure shear, SHELL181 vs closed form | < 5% |
| V3 | Plate with hole in tension vs Peterson (re-run of legacy Stage D, native Windows) | < 3% |
| V4 | Web in-plane stress: shell M-S vs plane stress M-P | < 3% |
| V5 | Mesh convergence of max σ_vm and λ1, 3 global levels + GCI (Roache); SHELL181 vs SHELL281 | GCI < 5% |
| V6 | Equilibrium: reactions = applied loads | < 0.1% |
| V7 | Perforated plate in shear vs published trend | Within the published scatter |

## 8. Design space and datasets

| Variable | Range |
|---|---|
| t_w | 0.6 – 1.2 mm |
| n holes | 1, 2, 3 |
| r_d = d/h_local | 0.30 – 0.65 |
| Offset (n = 1) | ±20% of the bay |
| (v2.1) lip | none / 45° / 90°, height 3–8 mm |

| Dataset | Size | Sampling |
|---|---|---|
| DS-A train | ~400 | Latin hypercube, stratified by n, fixed seed |
| DS-B test | ~60 | Independent seed |
| DS-C sensitivity | ~30–50 | BC, f_IS, split, k_span, station corners |

- Disk: keep `.rst` (outside git), `results.json`, `.inp`; delete `.full/.esav/.db`. Datasets (CSV) are committed; raw runs are not.
- Run time: measured on day 1 (expected 10–25 s/case incl. buckling) → DS-A + DS-B ≈ 2–4 h overnight.

## 9. Optimisation and ML (after the datasets)

1. FE-only optimum: minimum mass subject to the margins in section 5 (SLSQP / differential evolution on a reduced space).
2. Surrogates: Gaussian process (Matern 5/2) and gradient boosting for λ1, σ_vm, δ. Mass stays analytic. 5-fold cross-validation + held-out set; error reported near the feasibility boundary.
3. Bayesian optimisation candidates → FE confirmation.
4. Framing: the surrogate is justified by buckling solves + more variables, not by "FE is slow".

## 10. Repository and reproducibility

- GitHub: `adityayargal/Automated-Wing-APDL`. **uv** project (`pyproject.toml`, `uv.lock`, `.python-version`), so `uv sync` restores the exact environment.
- **Native Windows** (ANSYS 2022 R1). Legacy WSL scripts ported: paths from `ANSYS_EXE`, `APDL_RUN_ROOT`, `APDL_OUT_ROOT`; no self-modifying config; no automatic git commits from scripts.
- Layout:
  - `src/apdl_pipeline/`: legacy v1, ported
  - `src/rib_v2/`: new (to be built)
  - `legacy/results/`: small v1 artifacts (inp/err/txt/csv/png)
  - `docs/`: plan, audit, load derivation, verification, errata
  - `data/`: v2 datasets
  - `runs/`, `outputs/`: git-ignored
- Every dataset row records the commit hash and input parameters.

## 11. Timeline

| Day | Work | Shown to the team |
|---|---|---|
| 1 | Repo + ported legacy, verified by re-running legacy Stage D natively. H1 load derivation + wing box (H3). Shell model build. V1, V2, V6 | Load sheet, model images, first verification table |
| 2 | V3–V5, H2/H4–H6 checks, BC sensitivity, DS-A/DS-B overnight | Datasets + first plots (mass vs λ1, effect of t_w, r_d, n) |
| 3 | Partial-outcome brief for the professor | **Feedback checkpoint** |
| 4–6 | Lips/ellipses, optimisation, ML, final report | Full results |

## 12. Limitations that remain (stated upfront)
- Linear buckling, no imperfections or post-buckling/diagonal tension (conservative).
- Isolated rib: skin and spars represented by BCs. Skin shear-flow and torsion load path not modelled.
- Simplified chordwise and spanwise loads (sensitivity-checked). Cantilever wing assumed (a strut-braced wing gives much lower crushing).
- Sharp bend corners; no fasteners, fatigue or test validation.

## 13. Progress log

### Day 1 (2026-11-30): done
- `src/rib_v2/`: reference data, NACA geometry + hole layout/validity rules, derived loads (Schrenk, thin-airfoil chordwise fraction, wing-box crushing), APDL shell generator (SHELL181, static + buckling), case runner with commit-hash stamping.
- **H1/H3** → [docs/load_derivation.md](../v2/load_derivation.md):
  - f_IS = 0.385; P_IS = 850 N ultimate.
  - M(η = 0.3) = 36.0 kN·m; crushing 3.32 kN per cap ultimate (1.48 kN limit).
  - **Crushing ≈ 3.9 × air load.**
- **V1** mass < 0.01%, **V6** equilibrium exact, **V2** SHELL181 shear buckling +0.96% (2.5 mm) / +2.2% (5 mm) → [docs/verification_day1.md](../v2/verification_day1.md).
- First rib results at limit load, t = 0.8 mm:

  | Configuration | λ₁ | Mass |
  |---|---|---|
  | Solid | 1.98 | 0.298 kg |
  | 3 holes, r_d 0.5 | 1.40 | 0.263 kg |
  | 2 holes, r_d 0.6 | 1.26 | 0.264 kg |

  λ₁ changes by 0.05% from a 3 mm to a 2 mm mesh. Run time is ~35 s per case.
- Open issues: SHELL281 edge-load lumping; the web-only σ_vm maximum isn't mesh-converged (7.9%). H4 needs a like-for-like uniform-shear panel.

### Day 2 (next)
V4, V5 (GCI), V7, H2/H4–H9, BC/load sensitivity (DS-C), test parallel jobs, then DS-A/DS-B generation.
