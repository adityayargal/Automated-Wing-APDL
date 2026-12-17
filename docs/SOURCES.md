# Sources: what backs each number in the project

Every source the project used, what was taken from it and where it is used, checked against the code.
Sources fall into four groups, by how much of each was actually read.

## 1. Read, and numbers or formulas taken from them

| Source | What we took | Where it is used |
|---|---|---|
| Grosskurth, J. F., White, R. N., Galaher, R. E., & Thomas, G. B. (1975). *Shear buckling of square perforated plates* (NASA CR-132548). [NTRS](https://ntrs.nasa.gov/citations/19750004292) | Test set-up: 10 × 10 × 0.063 in clamped aluminium plate, central hole, d/b = 0, 0.2, 0.4, 0.6, E = 10.2 × 10⁶ psi. Test buckling loads 5400 / 4100 / 2700 / 2200 lb; NASA analysis 4954 / 3940 / 3014 / 2482 lb. The form of their buckling number N (p. 18), copied by our Λ = λPh/(Et³) | `src/rib_v2/verify/nasa_cr132548.py` → `data/v2_surrogate/nasa_cr132548.json` (`uv run rib-nasa`): within 3% of NASA's analysis, 13% of its tests. `dataset.py`: definition of Λ |
| Federal Aviation Administration (2011). 14 CFR §23.337 and §23.303. [23.337](https://www.govinfo.gov/content/pkg/CFR-2011-title14-vol1/pdf/CFR-2011-title14-vol1-sec23-337.pdf), [23.303](https://www.govinfo.gov/content/pkg/CFR-2011-title14-vol1/pdf/CFR-2011-title14-vol1-sec23-303.pdf) | Limit load factor 3.8 (normal category); factor of safety 1.5, so ultimate = 5.7 | `reference.py` (tag REG), `loads.py`, `wing.py` |
| Kuhn, P. (1942). *The strength and stiffness of shear webs with and without lightening holes* (NACA ARR). [NTRS](https://ntrs.nasa.gov/citations/19930093371) | "Edge support": real structures lie between simply supported and clamped edges | The hinged and clamped bounds: `dataset.py`, `apdl_shell.BCSpec` |
| Middle East Technical University (2017). *AE462 Design of aerospace structures: term project notes*. [PDF](http://www.ae.metu.edu.tr/~ae462/17/AE462_Term_Project_2017.pdf) | Crushing load N = M²·z·t·s / (E·I²) | `wing.py`, `loads.py` (see section 5). Course notes: cite a textbook as well |

## 2. Standard formulas, cited to the usual textbook (not opened during the project)

| Source | What we took | Where it is used |
|---|---|---|
| Schrenk, O. (1940). *A simple approximation method for obtaining the spanwise lift distribution* (NACA TM 948). [NTRS](https://ntrs.nasa.gov/citations/19930094469). Record checked, not read in full | Spanwise lift = mean of the planform chord and an elliptic chord (factor 1.107 at 30% span) | `loads.schrenk_factor`, `wing.schrenk_chord` |
| Timoshenko, S. P., & Gere, J. M. (1961). *Theory of elastic stability*; Bruhn, E. F. (1973). *Analysis and design of flight vehicle structures* | τ_cr = kπ²E/(12(1−ν²))(t/b)², k = 5.35 + 4(b/a)²; plate buckling hand check | `verify/v2_shear_plate.py` (+7.3% → +0.96% as the mesh refines), `verify/hand_crush.py` (+0.7%) |
| Abbott, I. H., & von Doenhoff, A. E. (1959). *Theory of wing sections* | NACA 2412 shape equations; thin-airfoil pressure shape; zero-lift angle −2.1° | `geometry.py`; `loads.py` (share between spars f = 0.385); `reference.py` |
| Roache, P. J. (1994). Perspective: A method for uniform reporting of grid refinement studies. *J. Fluids Eng.*, 116(3), 405–413 | Grid convergence index, safety factor 1.25 | `verify/mesh_check.py` (worst GCI: λ 1.3%, hole stress 2.4%, deflection 1.2%) |
| Typical 2024-T3 handbook values (MMPDS/ASM level) | E = 72.4 GPa, ν = 0.33, ρ = 2780 kg/m³, yield 345 MPa, ultimate 483 MPa | `reference.Material`, marked in the code as placeholders for MMPDS B-basis allowables |

## 3. Method references for the ML part (the work used the libraries)

| Source | Method | Implementation |
|---|---|---|
| Rasmussen, C. E., & Williams, C. K. I. (2006). *Gaussian processes for machine learning*. MIT Press | Gaussian-process regression | scikit-learn `GaussianProcessRegressor`, Matérn ν = 2.5 (`surrogate.py`) |
| Friedman, J. H. (2001). Greedy function approximation: A gradient boosting machine. *Ann. Statist.*, 29(5), 1189–1232 | Gradient boosting | scikit-learn `GradientBoostingRegressor` (`surrogate.py`, `validate.py`) |
| McKay, M. D., Beckman, R. J., & Conover, W. J. (1979). *Technometrics*, 21(2), 239–245 | Latin hypercube sampling | SciPy `qmc.LatinHypercube` (`dataset.py`) |
| ANSYS, Inc. (2022). *Mechanical APDL 2022 R1* documentation | SHELL181 options, Block Lanczos buckling | `apdl_shell.py` |

## 4. Looked at but not used for any number

| Source | Status |
|---|---|
| Polagangu, J., Murali Krishna, D., Gaddikeri, K. M., & Byji, V. (2009). *Finite element analysis of inter spar ribs of composite wing of light transport aircraft against Brazier load*. NAL. [academia.edu](https://www.academia.edu/78822130/Finite_Element_Analysis_of_Inter_Spar_Ribs_of_Composite_Wing_of_Light_Transport_Aircraft_against_Brazier_Load), [CORE PDF](https://core.ac.uk/download/11874818.pdf) | Both downloads returned 403. **Abstract only**: confirms inter-spar ribs are checked against Brazier load by linear buckling, and that crimping hole edges improves buckling. **No number, formula or boundary condition was taken from it.** Do not cite it as a data source until the paper is read |
| Aerostructural optimisation of flexible wings ([PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC12689710/)); trailing-edge rib buckling under Brazier load ([ResearchGate](https://www.researchgate.net/publication/324129218_Buckling_Analysis_of_Carbon_Epoxy_Trailing_Edge_Wing_Rib)) | Search summaries only (`docs/guide/project_101.md`); not read |
| GitHub search for ready-made rib datasets | Nothing suitable found |
| Gemini specification | Reviewed critically as input (`docs/plans/`), not a source |

## 5. What backs the crushing (Brazier) load

No paper or textbook was read for this load. Its backing is a derivation from beam bending plus the METU AE462 notes.

Derivation (`docs/v2/load_derivation.md`, `src/rib_v2/loads.py`):
1. Bending moment M at the rib station: regulation load factor (14 CFR 23.337) × Schrenk lift, cantilever wing, no inertia relief.
2. Idealised wing box: two covers of area A = M/(hσ), a depth h apart, each at stress σ.
3. Curvature κ = M/(EI) = 2σ/(Eh).
4. Inward force on the rib per cover: W = σ·A·κ·s = **2σ·M·s / (E·h²)**, s = rib spacing (350 mm).
5. Reference station: 3,321 N per cap at ultimate; 1,476 N at limit (÷ 1.5², because the load grows with M²).

| Part | Backing |
|---|---|
| Mechanism (curved covers squeeze the rib) | Standard structures theory, originally Brazier (1927); named, not read |
| Bending moment M | 14 CFR 23.337 + Schrenk |
| Formula | Our derivation; same result as the METU AE462 notes |
| Cover stress σ = 250 MPa | **Assumed.** 200 / 300 MPa changes the load by ±20% (2,657 to 3,985 N at ultimate) |
| Check of the load's size | **None.** `hand_crush.py` checks ANSYS buckling under a given crushing load, not the load itself |

To strengthen it: cite a textbook giving the rib crushing load (for example Niu, *Airframe Structural Design*, or Megson, *Aircraft Structures*) after checking the page; read the Polagangu paper and compare its Brazier load; state σ = 250 MPa as an assumption with the ±20% sensitivity.

## 6. Assumed values with no source yet

Tagged TYP in `src/rib_v2/reference.py`:
- Aircraft: 1100 kg, 16.2 m², 11 m span, section lift coefficient 1.3
- Wing box: spars at 20% and 65% of chord, rib spacing 350 mm, skin 0.8 mm, flange 15 mm
- Load split: 70% of the air load into the top cap; cover stress 250 MPa
- Hole rules: spar edge distance 0.25 h, ligament 0.15 h, spacing 0.5 d (from the v2 plan, not a cited source)

The sheet gauges (0.020–0.080 in) are standard US sheet sizes.

## 7. Known issue in the slides

`docs/presentation/Wing_Rib_FEM_EL_Presentation.pptx`, slide 5, says Kuhn found that flanged holes "recover much of" the lost strength. That was not checked against the report; only the edge-support statement above was. Reword it before presenting.
