# Plan v2: Defensible Wing Rib Study (continuation of the existing pipeline)

Status: **DRAFT, awaiting approval.** Nothing will be built or run until you approve.
Date: 2026-11-30

---

## 0. What this plan changes, in one paragraph

The old project studied a 200 × 70 mm clamped rectangle under a load chosen so that the biggest hole ends up at exactly 90% of the allowable. v2 replaces that with an **inter-spar rib of a named reference aircraft class**:
- airfoil-contoured geometry,
- loads derived from the regulations,
- spar-attachment boundary conditions, checked for sensitivity,
- full-field stress with no 30 mm exclusion window,
- **buckling**, which for realistic rib gauges is the failure mode that actually governs.

The existing automation (APDL generator, batch runner, sampling, verification habits) is reused. The old folders are **not modified**. All new work goes in `C:\fea\v2\`.

Why buckling has to be included, from a quick estimate made for this plan: with realistic light-aircraft rib gauges (0.6–1.0 mm), the ultimate shear in the web (~5–15 MPa) is of the same order as the elastic shear-buckling stress (~5–16 MPa), while von Mises stress stays far below yield. A strength-only study would give trivial margins. Lightening holes matter **because** of buckling, and that is also why real ribs have lipped holes and beads. Building the story around this is what makes it defensible.

---

## 1. This machine (checked 2026-11-30)

| Item | Found |
|---|---|
| ANSYS | 2022 R1 (`C:\Program Files\ANSYS Inc\v221\ansys\bin\winx64\ANSYS221.exe`), license environment variables set, license file present |
| Python (Windows) | 3.14 with numpy, scipy, matplotlib, scikit-learn already installed |
| WSL | `Ubuntu` and `Ubuntu-24.04` (WSL2, both stopped) |
| Disk / RAM | ~240 GB free / 15.4 GB |
| Old run folder `C:\ribtest` | Does not exist (old scripts hard-code it) |

**Recommendation: run Python natively on Windows, not through WSL.** ANSYS is a Windows program and Python 3.14 with all needed packages is already installed on Windows. Running natively removes the "three WSL interop rules" and all `/mnt/c/...` paths. WSL brings no benefit here. (Decision D2.)

---

## 2. Reference rib definition (the "defensible starting point")

Every value is tagged with where it comes from:
- **[REG]** regulation
- **[LIT]** textbook or handbook (to be cited in the report)
- **[TYP]** typical for the aircraft class (stated as an assumption)
- **[SENS]** assumption whose effect is checked with a sensitivity run

### 2.1 Reference aircraft class (Decision D1)
Proposed: **a generic 4-seat light aeroplane certified under CS-23 / 14 CFR Part 23, normal category.** It is not a specific branded aircraft; the parameters are just typical of the class.

| Parameter | Value | Tag |
|---|---|---|
| Max take-off mass | 1100 kg | [TYP] |
| Wing area S | 16.2 m² | [TYP] |
| Wing loading W/S | ≈ 666 Pa | derived |
| Limit manoeuvre load factor n_lim | 3.8 | [REG] CS-23 / Part 23 normal category (exact clause to be cited) |
| Factor of safety | 1.5 → n_ult = 5.7 | [REG] CS 23.2230 / FAR 23 (ultimate = 1.5 × limit) |
| Airfoil | NACA 2412 (classic GA section, analytic definition) | [LIT] NACA four-digit equations |
| Chord at the rib station | 1500 mm | [TYP] |
| Front / rear spar location | 0.20c / 0.65c → inter-spar length 675 mm | [TYP][SENS] |
| Rib spacing (tributary width) | 350 mm | [TYP][SENS] (300–400 mm) |

Alternative if you prefer a transport aircraft: CS-25 class (n_lim = 2.5, thicker ribs, larger loads). The numbers are harder to back with public sources, so I recommend CS-23.

### 2.2 Rib geometry (inter-spar segment)
NACA 2412 at c = 1500 mm (computed from the analytic equations):

| x/c | 0.20 | 0.30 | 0.40 | 0.50 | 0.60 | 0.65 |
|---|---|---|---|---|---|---|
| Rib depth (mm) | 172 | 180 | 174 | 159 | 137 | 124 |

- Web: flat sheet whose top and bottom edges follow the airfoil contour (minus skin thickness), between the spar lines.
- Caps: bent flanges perpendicular to the web (shell elements), width 15 mm [TYP], same gauge as the web.
- Web thickness t_w: **design variable, 0.6–1.2 mm** [TYP]. Light-aircraft ribs are typically thin-gauge 2024-T3.
- Spar attachment: vertical rib-post or stiffener lines at each spar.

### 2.3 Material: Al 2024-T3 sheet
E = 72.4 GPa, ν = 0.33, ρ = 2780 kg/m³. Allowables: Fty, Ftu, Fsu, **taken from MMPDS (B-basis), cited in the report.** Typical values are ~345 / 483 MPa yield / ultimate; the design will use the lower MMPDS values. [LIT]

### 2.4 Load cases
| LC | Description | Basis |
|---|---|---|
| LC1 | Ultimate air load: n_ult × W/S × rib spacing, distributed along the chord according to a chordwise pressure shape. The inter-spar segment carries its own share plus the shear transferred from the nose segment. | [REG] + [LIT] (Megson / Niu rib load transfer). The chordwise shape will be taken from a cited simplified distribution and checked for sensitivity. [SENS] |
| LC2 (stretch goal) | Crushing load from wing bending curvature | [LIT] Niu / Megson formula. If it can't be sourced cleanly, it is listed as a limitation instead of being invented. |

Order of magnitude (computed for this plan): ultimate load per rib ≈ 2.0 kN over the full chord (W/S × 5.7 × 0.35 m × 1.5 m).

### 2.5 Boundary conditions
- **Baseline:** spar lines restrained in vertical and out-of-plane translation (shear transfer to the spar web), with one point restrained in the chordwise direction (no rigid-body motion).
- Cap lines restrained out-of-plane, because the skin is riveted to them.
- **Sensitivity runs:** spar line pinned vs clamped (rotation fixed), and skin restraint on vs off. These give the upper/lower bounds the old project never had.
- Corner singularities: the supports are distributed lines (no point loads), corners are filleted with a stated radius, and the stress criterion excludes only a stated 1–2 element band at the restrained lines. That band is **shown** to be mesh-dependent.

---

## 3. FE models

| Model | Elements | Purpose |
|---|---|---|
| **M-S (main)** | SHELL181 (or SHELL281) web + flange shells | Static stress **and** linear eigenvalue buckling (first eigenvalue λ1 at ultimate load) |
| M-P (check) | PLANE183 plane stress (reuses the old generator logic) | Cross-checks in-plane stresses against M-S on the same geometry |

**Outputs per case:**
- mass
- maximum von Mises in the web (full field, with the documented band exclusion)
- maximum shear stress
- maximum hole-edge stress
- maximum deflection
- **λ1** (first buckling load factor) and its mode shape (saved as an image for selected cases)
- margins of safety: MS_strength = Ftu/σ − 1 at ultimate, MS_yield at limit, MS_buckling = λ1 − 1

**Feasibility criteria:**
- σ_vm(ult) ≤ Ftu
- σ_vm(limit) ≤ Fty
- λ1 ≥ 1.0 at limit load (no buckling below limit load; conservative, stated as such)
- Optional variant: λ1 ≥ 1.0 at ultimate load

---

## 4. Verification ladder (done before any dataset)

| # | Check | Pass criterion |
|---|---|---|
| V1 | Mass: element volumes vs CAD | < 0.1% |
| V2 | Simply supported plate in pure shear (SHELL181) vs τ_cr = k π² D/(b² t), k = 5.35 + 4(b/a)² | < 5% |
| V3 | Plate with circular hole in tension (reuse old Stage D) | < 3% vs Peterson |
| V4 | Rib in-plane stress, shell vs plane stress on the same geometry | < 3% |
| V5 | Mesh convergence on **the actual quantities used** (max σ_vm, λ1) with 3 global refinement levels + Grid Convergence Index (Roache) | GCI < 5% |
| V6 | Load equilibrium: total reaction = applied load | < 0.1% |
| V7 | Buckling of a perforated plate in shear vs a published trend (Roberts & Azizian type) | Qualitative / within the published scatter |

---

## 5. Design space and datasets

**Variables (v2.0, days 1–2):**
| Variable | Range |
|---|---|
| Web thickness t_w | 0.6 – 1.2 mm |
| Number of holes n | 1, 2, 3 (evenly placed between the spars) |
| Hole diameter ratio d/h_local | 0.30 – 0.65 |
| Hole position offset (for n = 1) | ± 20% of the bay |

Hole spacing rule: ligament between holes ≥ 0.5 d, edge distance ≥ 0.25 h. Geometry that breaks the rules is rejected before solving (reuses the old validity guard).

**Stretch variables (v2.1):** lipped hole (lip height 0–8 mm, 45° or 90°), elliptical holes with orientation angle.

| Dataset | Size | Sampling |
|---|---|---|
| DS-A strength + buckling | ~400 cases | Latin hypercube, fixed seed; stratified by n |
| DS-B held-out test | ~60 cases | Separate seed |
| DS-C BC / load sensitivity | ~30 cases | Corners of the space × BC variants |

**Run cost (estimate, to be measured on day 1):**
- ~10–20 s per case (ANSYS start-up dominates) → ~460 cases ≈ 2–3 h of sequential solving.
- 2–3 parallel jobs if the license allows.
- **Disk:** keep `.rst`, `results.json` and `.inp`; delete `.full`, `.esav` and `.db` after extraction (~5 GB total).

---

## 6. Optimisation and ML (after the datasets)

1. Baseline answer without ML: minimum mass subject to MS ≥ 0, found with a real optimiser (SLSQP / differential evolution) on the FE model for a reduced set of variables.
2. Surrogates: Gaussian process (Matern 5/2) and gradient boosting for σ_vm, λ1 and δ. Mass stays analytic. 5-fold cross-validation plus the held-out set; error reported **near the feasibility boundary**.
3. Bayesian optimisation proposes candidates → FE confirms them → report how well the surrogate matched FE.
4. Honest framing: the surrogate is justified by the buckling solve and by the later lip/ellipse variables, not by claiming FE is slow.

---

## 7. Timeline

| Day | Work | Output you can show |
|---|---|---|
| **1** | `v2/` scaffold (native Windows runner, NACA geometry, shell model, LC1 load derivation, BCs). Verification V1, V2, V3, V6. Measure run time. | Model images, load-derivation sheet, verification table |
| **2** | V4, V5 (mesh/GCI), BC sensitivity, then generate DS-A + DS-B overnight | Dataset CSV + first plots (mass vs λ1, mass vs σ, effect of t_w and d/h) |
| **3** | Partial-outcome brief (Markdown/PDF, 4–6 pages) for the professor | **Feedback checkpoint** |
| 4–6 | Lipped holes / ellipses, real optimiser, ML surrogate, final report | Full results |

**Realistic expectation:** a credible partial outcome in **2–3 days**. Getting a dataset in 1–2 days depends on the shell model building cleanly on day 1. The main risk is APDL geometry for airfoil contours with holes and flanges (mitigation: build the 2D web first, then add the flanges).

---

## 8. Folder layout (old files untouched)

```
C:\fea\v2\
  src\rib_v2\        config.py (geometry/material/loads), apdl_shell.py, apdl_plane.py,
                     runner_win.py, sampling.py, extract.py, verify\*.py, analysis\*.py
  runs\              one folder per case (inp, rst, results.json)
  data\              DS-A, DS-B, DS-C CSVs + schema description
  figures\
  docs\              load_derivation.md, verification.md, partial_outcome.md
  PARAMETERS.md      every parameter with value, source tag and citation
```
I'll set up a local git repository in `v2\` so every result can be traced to a commit.

**Reused from the old project:** APDL generation pattern and validity guards (`config.py`), runner logic (timeouts, resume, `.err` parsing; the WSL parts removed), Latin hypercube sampler, Stage D benchmark, post-processing and Pareto code.
**Not reused:** the old geometry, the back-calculated load, the 30 mm window metric, and the README/PDF claims. The old results are kept only as "legacy, superseded".

---

## 9. Decisions needed from you before I start

| # | Decision | My recommendation |
|---|---|---|
| D1 | Reference aircraft class | CS-23 light aircraft (as above) |
| D2 | Run on native Windows Python or WSL Ubuntu | **Native Windows** |
| D3 | Scope for days 1–2 | Circular holes, t_w, n, d/h; lipped holes later |
| D4 | Buckling criterion | λ1 ≥ 1 at limit load (main), at ultimate (variant) |
| D5 | Fixing the old README/PDF errors | Leave the old files untouched; record the corrections in `v2/docs/legacy_errata.md` |
| D6 | Parallel ANSYS jobs | Start with 1; test 2–3 once license behaviour is confirmed |

## 10. Known limitations that will remain (to be stated upfront)
- Linear buckling only. No post-buckling or diagonal-tension capacity (conservative). No geometric imperfections.
- Single rib, isolated. Skin and spars are represented by boundary conditions, not modelled.
- Chordwise load shape is simplified (sensitivity-checked). No test validation; validation is against benchmarks and literature only.
- No fatigue or fastener analysis.
